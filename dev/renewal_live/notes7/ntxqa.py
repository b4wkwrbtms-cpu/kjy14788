# 무명 출처 정리(ntx) 검사. 사용: python3 notes7/ntxqa.py ntx40_1_4
import json, os, re, sys, collections
R = '/home/claude/renewal'; fid = sys.argv[1]
sys.path.insert(0, f'{R}/notes7')
import grko, anon
pk = json.load(open(f'{R}/notes7/nt/xpk/{fid}.json'))
err = []; warn = []
HAPSHO = re.compile(r'(습니다|입니다|합니다|십시오|습니까)[.?!\"”]')
TC = re.compile(r'이 카드(는|로|가|에서)|제 판단|제 정리|제 추론|(?<!책 본문은 )확인하지 못했|읽지 못했|요약으로만|꾸러미')
MARK = re.compile(r'\((?:문장|문단|설교자)[^)]{0,80}(?:삭제|지움|뺌|밝히)|삭제\)|또는 앱 안에서')
SWAP = re.compile(r'설교|해석|읽기|주석|견해|설명')
def rows(kind):
    p = f'{R}/notes7/nt/{kind}/{fid}.jsonl'; out = []
    if not os.path.exists(p): return out
    for i, l in enumerate(open(p)):
        if l.strip():
            try: out.append(json.loads(l))
            except Exception as e: err.append(f'{kind} {i + 1}번째 줄 JSON 오류 {e}')
    return out
VL = rows('vlog'); CF = rows('cfix'); SRC = rows('src')
C = {x['id']: x for x in pk['cards']}
cardtext = {k: json.dumps(v['card'], ensure_ascii=False) for k, v in C.items()}
srcnow = {k: json.dumps(v.get('src') or [], ensure_ascii=False) for k, v in C.items()}
for r in SRC: srcnow[r['id']] = json.dumps(r.get('src') or [], ensure_ascii=False)
byid = collections.defaultdict(list)
for r in VL:
    if r.get('verdict') not in ('유지', '이름 붙임', '본문 읽기로', '뺌'): err.append(f'판정 값 이상 {r.get("id")} [{r.get("verdict")}]')
    if not (r.get('evidence') or '').strip(): err.append(f'근거 없음 {r.get("id")} [{(r.get("text") or "")[:20]}]')
    byid[r.get('id')].append(r)
cfby = collections.defaultdict(list)
for r in CF: cfby[r['id']].append(r)
# 걸린 것마다 판정이 있는지
for cid, x in C.items():
    vs = byid.get(cid, [])
    for f in x['flags']:
        key = f['text'][:25]
        hit = [v for v in vs if (v.get('text') or '')[:20] and ((v.get('text') or '')[:20] in f['text'] or key[:20] in (v.get('text') or ''))]
        if not hit: err.append(f'판정 누락 {cid} [{f["kind"]}] {f["text"][:30]}'); continue
        v = hit[0]
        if v['verdict'] != '유지':
            touched = [c for c in cfby.get(cid, []) if c['old'] and (c['old'][:20] in f['text'] or f['text'][:20] in c['old'])]
            if not touched: err.append(f'{v["verdict"]} 판정인데 고친 줄 없음 {cid} {f["text"][:30]}')
for r in CF:
    cid = r.get('id'); old = r.get('old') or ''; new = r.get('new')
    if cid not in C: err.append(f'꾸러미에 없는 카드 {cid}'); continue
    if not old or old not in cardtext[cid] and grko.fix_para(old)[0] not in cardtext[cid]: err.append(f'old 를 카드에서 못 찾음 {cid} [{old[:30]}]')
    if new is None: err.append(f'new 없음 {cid}'); continue
    if MARK.search(new): err.append(f'지시 글이 new 에 들어감 {cid} [{new[:40]}]')
    if new:
        if anon.find(new): err.append(f'고친 글에 아직 누구인지 없는 남의 말 {cid} [{anon.find(new)[0][:50]}]')
        if HAPSHO.search(re.sub(r'[“‘][^”’]*[”’]', '', new)): err.append(f'합쇼체 {cid}')
        if TC.search(new): err.append(f'작업 말 {cid} [{new[:40]}]')
        if grko.fix_para(new)[1]: err.append(f'헬라어에 한글 읽기 없음 {cid}')
        # 낱말만 바꾼 것
        a = SWAP.sub('X', old); b = SWAP.sub('X', new)
        if a == b and old != new: err.append(f'낱말만 바꿈(설교→해석 등) {cid} [{new[:40]}]')
for v in VL:
    if v.get('verdict') == '이름 붙임':
        cid = v['id']; names = re.findall(r'[가-힣A-Za-z·]{2,}', v.get('evidence', ''))
        news = ' '.join((c.get('new') or '') for c in cfby.get(cid, []))
        for n in ['칼뱅', '루터', '웨슬리', '스펄전', '켈러', '로이드존스', '헨리', '아우구스티누스', '크리소스토무스', '아퀴나스', '마이어', '벵겔', '반스', '엘리콧', '풀핏', '제이미슨', '벤슨', '클라크', '케임브리지', '엑스포지터스', '빈센트', '예레미아스', '히에로니무스', '오리게네스', '장진명', '유기성', '매클래런', '카슨', '프랜스', '키너', '콘스터블', 'IVP']:
            if n in news and n not in srcnow.get(cid, ''): err.append(f'{n} 이름을 붙였는데 출처 칸에 없음 {cid}')
        if not re.search(r'https?://|/home/claude/private|쪽|\d+:\d+', v.get('evidence', '')): err.append(f'이름 붙임 근거에 확인한 원문 주소·쪽이 없음 {cid}')
for e in err[:100]: print('오류', e)
print('판정', collections.Counter(v.get('verdict') for v in VL))
print('오류', len(err))
