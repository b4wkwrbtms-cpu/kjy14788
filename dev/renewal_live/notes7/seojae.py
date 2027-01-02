#!/usr/bin/env python3
# 서재: 로컬에 받아 둔 공개 주석·사전을 절 단위로 읽고, 인용이 정말 그 글에 있는지 기계로 확인한다. (12-26)
#   python3 seojae.py v 42 2 7 (또는 7-12)  그 절을 다룬 주석 전부(작품마다 앞 1,200자). --full 이면 전문, --w gill,calvin 이면 그 작품만
#   python3 seojae.py q john-gill 42 2 7 "exact english words"     인용이 그 주석의 그 절(앞뒤 절 포함)에 글자 그대로 있는지
#   python3 seojae.py s 42 2 "phrase"     그 장 주석 전체에서 말 찾기
#   python3 seojae.py lex G4991 | H3444   STEPBible 짧은 사전
#   python3 seojae.py x 42 2 7            교차 참조(OpenBible)
# 인터넷을 열지 않는다. 자료는 /home/claude/lib/cm (없으면 tools/lib_build.sh).
import json, os, re, sys, unicodedata
L = '/home/claude/lib/cm'
OSIS = "Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev".split()
# 누가 쓴 글인가(카드에서 부르는 이름, 소개말). 사람이 다 쓰지 않은 책은 책 이름으로 부른다.
WHO = {
 'john-calvin': ('칼뱅', '16세기 종교개혁자 장 칼뱅', '칼뱅, 『성경 주석』'),
 'john-gill': ('존 길', '18세기 영국의 침례교 목사이자 성경 주석가 존 길', '존 길, 『신구약 주해』'),
 'matthew-henry': ('매튜 헨리 주석', '17–18세기 영국 목사 매튜 헨리의 주석(로마서부터는 헨리가 죽은 뒤 다른 목사들이 그의 노트로 마무리)', '매튜 헨리, 『성경 전권 주석』'),
 'barnes': ('앨버트 반스', '19세기 미국의 장로교 목사 앨버트 반스', '앨버트 반스, 『신약 주해』'),
 'adam-clarke': ('애덤 클라크', '18–19세기 영국의 감리교 신학자 애덤 클라크', '애덤 클라크, 『성경 주석』'),
 'jamieson-fausset-brown': ('JFB 주석', '19세기 영국의 세 목사 제이미슨·포셋·브라운이 함께 쓴 주석', '제이미슨·포셋·브라운, 『성경 전권 주석』'),
 'keil-delitzsch': ('카일·델리취 주석', '19세기 독일의 구약학자 카일과 델리취가 쓴 구약 주석', '카일·델리취, 『구약 주석』'),
 'lightfoot': ('존 라이트풋', '17세기 영국의 히브리 문헌 학자 존 라이트풋', '존 라이트풋, 『히브리·탈무드 주해』'),
 'catena': ('『황금 사슬』', '13세기 토마스 아퀴나스가 교부들의 풀이를 절마다 모은 『황금 사슬』(말한 교부의 이름으로 인용)', '토마스 아퀴나스 엮음, 『황금 사슬』'),
 'luther': ('루터', '16세기 종교개혁자 마르틴 루터', '루터, 성경 본문 주해 모음'),
 'tyndale': ('틴데일 스터디 노트', '틴데일 하우스 출판사가 공개한 현대 스터디 노트', 'Tyndale Open Study Notes (CC BY-SA)'),
 'pnt': ('『민중 신약 주해』', '19세기 미국 목사 B. W. 존슨의 『민중 신약 주해』', 'B. W. 존슨, 『민중 신약 주해』'),
 'tfg': ('『사복음서 대조 주해』', '맥가비와 펜들턴의 『사복음서 대조 주해』(1914)', '맥가비·펜들턴, 『사복음서 대조 주해』'),
 'burkitt': ('윌리엄 버킷', '17세기 영국 목사 윌리엄 버킷', '윌리엄 버킷, 『신약 주해』'),
 'abbott': ('『그림 신약』', '19세기 미국의 애벗 형제가 쓴 『그림 신약』', '애벗, 『그림 신약』'),
 'scofield': ('스코필드 주', '스코필드 관주 성경(1917)의 주', '스코필드 관주 성경 1917'),
 'ellicott': ('엘리콧 주석', '19세기 영국의 주교 찰스 존 엘리콧이 엮은 주석', '엘리콧 엮음, 『영어 독자를 위한 주석』'),
 'benson': ('조지프 벤슨', '18–19세기 영국의 감리교 목사 조지프 벤슨', '조지프 벤슨, 『신구약 주석』'),
 'pulpit': ('풀핏 주석', '19세기 영국의 설교자용 주석 모음 『풀핏 주석』', '『풀핏 주석』'),
 'poole': ('매튜 풀', '17세기 영국의 청교도 목사 매튜 풀', '매튜 풀, 『성경 주석』'),
 'wesley': ('존 웨슬리', '18세기 영국의 감리교 창시자 존 웨슬리', '존 웨슬리, 『신구약 주해』'),
 'barnes-ot': ('반스 구약 주해', '앨버트 반스의 이름으로 묶인 19세기 구약 주해(모세오경 등 많은 책은 다른 영국 학자들이 썼어요)', '반스, 『구약 주해』'),
 'cambridge': ('케임브리지 주석', '19세기 말–20세기 초 영국 학자들이 쓴 『케임브리지 학교용 성경 주석』', '『케임브리지 성경 주석(Cambridge Bible for Schools and Colleges)』'),
 'rashi': ('라시', '11세기 프랑스의 유대인 성경 주석가 라시', '라시, 「토라 주석」'),
 'ramban': ('람반(나흐마니데스)', '13세기 스페인의 유대인 성경 주석가 람반', '람반, 「토라 주석」'),
 'ibn-ezra': ('이븐 에즈라', '12세기 스페인의 유대인 성경 주석가 이븐 에즈라', '이븐 에즈라, 「토라 주석」'),
 'rashbam': ('라쉬밤', '12세기 프랑스의 유대인 성경 주석가, 라시의 외손자 라쉬밤', '라쉬밤, 「토라 주석」'),
 'spurgeon': ('스펄전', '19세기 영국의 설교자 찰스 스펄전(그 절을 본문으로 한 설교)', '스펄전 설교'),
 'kd2': ('카일·델리취 주석(다른 사본)', '19세기 독일의 구약학자 카일과 델리취가 쓴 구약 주석(서재 첫 사본에 빠진 글)', '카일·델리취, 『구약 주석』'),
 'geneva': ('제네바 성경 주', '16세기 종교개혁기 영어 제네바 성경의 난외주', '제네바 성경 난외주'),
 'maclaren': ('알렉산더 매클래런', '19세기 영국의 침례교 설교자 알렉산더 매클래런', '매클래런, 『성경 강해』'),
 'haydock': ('헤이독 주석', '19세기 영국 가톨릭 사제 조지 리오 헤이독의 주석', '헤이독, 『가톨릭 성경 주석』'),
 'bullinger': ('불링거', '19–20세기 영국의 성경학자 E. W. 불링거의 컴패니언 성경 주', '불링거, 『컴패니언 성경』'),
 'chrysostom': ('크리소스톰', '4세기 교부 요한 크리소스톰의 신약 설교', '크리소스톰, 신약 설교'),
 'augustine': ('아우구스티누스', '4–5세기 교부 아우구스티누스', '아우구스티누스'),
 'meyer': ('마이어', '19세기 독일 신약학자 H. A. W. 마이어', '마이어, 『신약 주석』'),
 'bengel': ('벵엘', '18세기 독일 신학자 J. A. 벵엘의 『그노몬』', '벵엘, 『그노몬』'),
 'vincent': ('빈센트', '19세기 미국 학자 마빈 빈센트의 『신약 낱말 연구』', '빈센트, 『신약 낱말 연구』'),
 'tod': ('스펄전 『다윗의 보고』', '스펄전의 시편 강해 『다윗의 보고』', '스펄전, 『다윗의 보고』'),
 'tyndale2': ('틴데일 스터디 노트(다른 사본)', '첫 사본에 빠진 글', 'Tyndale Open Study Notes (CC BY-SA)'),
 'jfb2': ('JFB 주석(다른 사본)', '첫 사본에 빠진 글', '제이미슨·포셋·브라운, 『성경 전권 주석』'),
 'clarke2': ('애덤 클라크(다른 사본)', '첫 사본에 빠진 글', '애덤 클라크, 『성경 주석』'),
 'calvin2': ('칼뱅(다른 사본)', '첫 사본에 빠진 글', '칼뱅, 『성경 주석』'),
 'gill2': ('존 길(다른 사본)', '첫 사본에 빠진 글', '존 길, 『신구약 주해』'),
 'sforno': ('스포르노', '16세기 이탈리아의 유대인 성경 주석가 스포르노', '스포르노, 「토라 주석」'),
 'chizkuni': ('히즈쿠니', '13세기 프랑스의 유대인 성경 주석가 히즈쿠니', '히즈쿠니, 「토라 주석」'),
 'expositor': ('『엑스포지터스 바이블』', '19세기 말 여러 설교자가 나누어 쓴 강해 모음', '『엑스포지터스 바이블』'),
 'dtn': ('다비 번역 주', '19세기 존 넬슨 다비의 번역 주', '다비 번역 주'),
}
def nz(s): return re.sub(r'[^a-z0-9α-ωא-ת]+', '', unicodedata.normalize('NFKD', s).lower())
def chap(w, b, c):
    f = f'{L}/{w}/{OSIS[b - 1]}/{c}.json'
    return json.load(open(f)) if os.path.exists(f) else None
def notes(w, b, c, v, pad=0):
    d = chap(w, b, c)
    if not d: return []
    return [e for e in d['entries'] if (e['c1'], e['v1'] - pad) <= (c, v) <= (e.get('c2') or e['c1'], (e.get('v2') or e['v1']) + pad)]
def works(): return [w for w in sorted(os.listdir(L)) if w in WHO]
def quote_ok(w, b, c, v, q):
    """인용 q 가 작품 w 의 그 절(앞뒤 3절, 없으면 장 전체) 글에 그대로 있나. '…' 로 이은 인용은 토막마다."""
    d = chap(w, b, c)
    if not d: return False, '그 장 없음'
    near = nz(' '.join(e['text'] for e in notes(w, b, c, v, 3))); whole = nz((d.get('intro') or '') + ' '.join(e['text'] for e in d['entries']))
    parts = [p for p in re.split(r'\s*(?:…|\.\.\.|\[\.\.\.\])\s*', q) if len(nz(p)) >= 8]
    if not parts: return False, '인용이 너무 짧음'
    for p in parts:
        if nz(p) in near: continue
        if nz(p) in whole: return True, '그 장의 다른 절 풀이에 있음'
        return False, f'없음: {p[:50]}'
    return True, '있음'
if __name__ == '__main__':
    a = sys.argv[1:]; full = '--full' in a; ws = None
    if '--w' in a: ws = a[a.index('--w') + 1].split(','); a = [x for i, x in enumerate(a) if x != '--w' and a[i - 1] != '--w']
    a = [x for x in a if x != '--full']
    if a[0] == 'v':
        b, c = int(a[1]), int(a[2]); v1, _, v2 = a[3].partition('-'); vv = range(int(v1), int(v2 or v1) + 1); seen = set()   # 절 범위 1-5 도 됨
        for w in works():
            if ws and not any(k in w for k in ws): continue
            for e in [e for v in vv for e in notes(w, b, c, v) if not ((w, str(e)[:300]) in seen or seen.add((w, str(e)[:300])))]:
                t = e['text'].strip(); rng = f"{e['c1']}:{e['v1']}" + (f"–{e['v2']}" if (e.get('v2') or e['v1']) != e['v1'] else '')
                print(f"\n## {w} [{WHO[w][0]}] {OSIS[b-1]} {rng} ({len(t)}자)\n" + (t if full or len(t) <= 1200 else t[:1200] + f' …[{len(t)-1200}자 더: --full --w {w}]'))
    elif a[0] == 'f':   # 2027-01-02: 낱말이 든 문단만 골라 보기(토큰 아끼기). f BB 장 절 "word1|word2" [--w 작품,작품] [문단 수=12]
        b, c = int(a[1]), int(a[2]); v1, _, v2 = a[3].partition('-'); pat = re.compile(a[4], re.I); mx = int(a[5]) if len(a) > 5 else 12; got = []
        for w in works():
            if ws and not any(k in w for k in ws): continue
            seen = set()
            for v in range(int(v1), int(v2 or v1) + 1):
                for e in notes(w, b, c, v):
                    k = (e['c1'], e['v1'], e['text'][:80])
                    if k in seen: continue
                    seen.add(k); wide = (e.get('v2') or e['v1']) - e['v1']
                    for p_ in re.split(r'\n\s*\n|(?<=[.!?])\s+(?=\(?\d+\)|Verse )', e['text']):
                        h = pat.findall(p_)
                        if h:
                            m = pat.search(p_); i = max(0, m.start() - 350) if len(p_) > 900 else 0
                            got.append((-len(set(str(x).lower() for x in h)), wide, w, f"{e['c1']}:{e['v1']}" + (f"–{e['v2']}" if wide else ''), ('…' if i else '') + p_[i:i + 900].strip() + ('…' if len(p_) > i + 900 else '')))
        got.sort(key=lambda g: g[:3]); print(f'문단 {len(got)}개 가운데 {min(mx, len(got))}개(낱말이 많이 든 차례)')
        for g in got[:mx]: print(f'\n## {g[2]} [{WHO[g[2]][0]}] {OSIS[b-1]} {g[3]}\n{g[4]}')
    elif a[0] == 'q':
        w, b, c, v, q = a[1], int(a[2]), int(a[3]), int(a[4]), a[5]; print(*quote_ok(w, b, c, v, q))
    elif a[0] == 's':
        b, c, q = int(a[1]), int(a[2]), nz(a[3])
        for w in works():
            d = chap(w, b, c)
            for e in (d or {}).get('entries', []):
                if q in nz(e['text']):
                    i = e['text'].lower().find(a[3].lower()[:12]); print(f"{w} {e['c1']}:{e['v1']} …{e['text'][max(0,i-150):i+300]}…\n")
    elif a[0] == 'lex':
        k = a[1]; d = json.load(open(f"{L}/lexicon/{'greek' if k[0] in 'Gg' else 'hebrew'}.json")); print(json.dumps(d.get(k.upper()) or d.get(k) or {x: d[x] for x in list(d)[:1]}, ensure_ascii=False)[:1500])
    elif a[0] == 'x':
        b, c, v = map(int, a[1:4]); d = json.load(open(f'{L}/crossrefs/{OSIS[b-1]}/{c}.json')); print(json.dumps(d.get(str(v)) or d, ensure_ascii=False)[:1500])
