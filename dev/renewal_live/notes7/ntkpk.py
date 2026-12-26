# 신약 보강(켈러 지점·IVP·설교자·이어지는 물음·카드 순서) 꾸러미. 장 하나 = 묶음 하나.
# 쓰기: python3 notes7/ntkpk.py 40 9 [40 10 ...]  → notes7/nt/kpk/ntk40009.json
import json, os, re, sys, glob, collections
R = '/home/claude/renewal'; P = '/home/claude/private'
sys.path.insert(0, f'{R}/notes7')
import forms as FM
NAMES = json.load(open(f'{R}/book_names.json'))
STOP = {'ὁ', 'καί', 'αὐτός', 'δέ', 'ἐν', 'εἰμί', 'εἰς', 'οὐ', 'ὅς', 'οὗτος', 'λέγω', 'ἐγώ', 'σύ', 'ὅτι', 'ἐκ', 'ἐπί', 'πρός', 'γάρ', 'μή',
        'τις', 'διά', 'ἀπό', 'ἀλλά', 'πᾶς', 'ἵνα', 'τίς', 'ὡς', 'κατά', 'μετά', 'ἤ', 'οὖν', 'τε', 'εἰ', 'ἔχω', 'γίνομαι', 'ἄν', 'ἐάν', 'περί', 'ὑπό', 'παρά'}
KO_ABBR = dict(zip(range(1, 67), '창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계'.split()))   # 12-26 전권(약어가 비면 아무 '1:8'이나 걸렸음)


def ivp_for(b, c, nv):
    vp = json.load(open(f'{P}/ivp/verse_pages.json')).get(str(b), {})
    hd = json.load(open(f'{P}/ivp/page_heads.json'))
    pages = collections.defaultdict(list)
    for v in range(1, nv + 1):
        for p in vp.get(f'{c}:{v}', []): pages[p].append(v)
    return [{'쪽': p, '쪽 머리글(항목 이름, 스캔이라 깨질 수 있음)': hd.get(str(p), ''), '이 장의 절': vs,
             '파일': f'{P}/ivp/pages/{p:04d}.txt'} for p, vs in sorted(pages.items(), key=lambda x: (-len(x[1]), x[0]))]


def text_hits(files, b, c):
    full = NAMES[b - 1]; ab = KO_ABBR.get(b, '')
    pat = re.compile(rf'({full}\s*{c}\s*장(?:\s*(\d+)\s*절)?|{full}\s*{c}\s*[:：]\s*(\d+)|(?<![가-힣]){ab}\s*{c}\s*[:：]\s*(\d+)|Matthew\s+{c}:(\d+))' if b == 40 else
                     rf'({full}\s*{c}\s*장(?:\s*(\d+)\s*절)?|{full}\s*{c}\s*[:：]\s*(\d+)|(?<![가-힣]){ab}\s*{c}\s*[:：]\s*(\d+))')
    out = []
    for f in files:
        try: L = open(f, encoding='utf-8', errors='ignore').read().split('\n')
        except Exception: continue
        for i, l in enumerate(L):
            for m in pat.finditer(l):
                v = next((g for g in m.groups()[1:] if g), None)
                out.append({'파일': f, '줄': i + 1, '절': int(v) if v else None, '앞뒤': l.strip()[:160]})
    return out[:40]


def freq(b, c, nv):
    cnt = collections.defaultdict(list); form = {}
    for v in range(1, nv + 1):
        try: ws = FM.words(b, c, v)
        except Exception: continue
        for w in ws:
            lem = w[1]
            if lem in STOP or len(lem) < 2: continue
            cnt[lem].append(v); form.setdefault(lem, w[0])
    return [{'원어 기본형': k, '처음 꼴': form[k], '횟수': len(vs), '절': sorted(set(vs))} for k, vs in sorted(cnt.items(), key=lambda x: -len(x[1])) if len(vs) >= 3]


def card_full(cd):
    return {k: cd.get(k) for k in ('t', 's', 'tm', 'bl', 'src', 'k')}


def kpk(b, c, fid=None):
    fid = fid or f'ntk{b}{c:03d}'
    mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))[c - 1]['v']
    krv = json.load(open(f'{R}/app/bible/krv/{b:02d}.json'))[c - 1]
    X = json.load(open(f'{R}/app/bible/x/{b:02d}.json')).get(str(c), {})
    NTJ = {}
    for f in glob.glob(f'{R}/app/bible/nt/*.json'): NTJ.update(json.load(open(f)))
    vs = []; own = {}
    for i, now in enumerate(mz):
        v = i + 1
        try: orig = [[w[0], w[1], FM.gr_label(w[2], w[1])] for w in FM.words(b, c, v)]
        except Exception as e: orig = f'원어 자료 못 읽음 {e}'
        cards = []
        for l in (X.get('ln') or {}).get(str(v), []):
            cd = NTJ.get(l[0]) or {}
            mine = l[0].startswith(f'nt-{b:02d}') or l[0].startswith(f'nn-{b:02d}')
            if mine: own[l[0]] = card_full(cd)
            cards.append({'id': l[0], '밑줄 낱말': l[1], '제목': cd.get('t'), '이 책 카드': mine, '연결 설명': l[3] if len(l) > 3 else ''})
        vs.append({'v': v, '지금': now, '개역한글': krv[i] if i < len(krv) else '', '원어': orig,
                   '절 풀이': [{k: n.get(k) for k in ('m', 'now', 't') if n.get(k)} for n in (X.get('vn') or {}).get(str(v), [])],
                   '밑줄 카드': cards, '켈러 지점(이미 표시됨)': (X.get('kp') or {}).get(str(v), [])})
    kel = sorted(glob.glob(f'{P}/keller/txt/*.txt'))
    ser = sorted(glob.glob(f'{P}/sermons/*.txt')) + sorted(glob.glob(f'{P}/hdg/*.txt'))   # 12-26 사용자: 하도균 교수 강의도("교수님의 시선도 참고하면 좋지")
    out = {'id': fid, 'b': b, 'book': NAMES[b - 1], 'c': c, '장 머리': {k: X.get(k) for k in ('t', 'q', 'g', 'one')},
           'verses': vs, '이 장 카드 전문': own,
           'IVP 쪽': ivp_for(b, c, len(mz)),
           '켈러 원고에서 이 장을 다룬 곳': text_hits(kel, b, c),
           '장진명·유기성 설교에서 이 장을 다룬 곳': text_hits(ser, b, c),
           '되풀이 원어(3회 이상)': freq(b, c, len(mz))}
    os.makedirs(f'{R}/notes7/nt/kpk', exist_ok=True)
    json.dump(out, open(f'{R}/notes7/nt/kpk/{fid}.json', 'w'), ensure_ascii=False, indent=1)
    print(fid, '절', len(vs), '이 장 카드', len(own), 'IVP 쪽', len(out['IVP 쪽']), '켈러', len(out['켈러 원고에서 이 장을 다룬 곳']),
          '설교', len(out['장진명·유기성 설교에서 이 장을 다룬 곳']), '되풀이', len(out['되풀이 원어(3회 이상)']))


if __name__ == '__main__':
    a = sys.argv[1:]
    for i in range(0, len(a), 2): kpk(int(a[i]), int(a[i + 1]))
