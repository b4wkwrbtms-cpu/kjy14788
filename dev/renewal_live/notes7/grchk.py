# 문법 근거 보충 점검. 쓰기: python3 notes7/grchk.py gr0101
import json, os, re, sys, glob
R = '/home/claude/renewal'; bid = sys.argv[1]
pk = json.load(open(f'{R}/notes7/gr/{bid}.json')); b = pk['b']
X = json.load(open(f'{R}/app/bible/x/{b:02d}.json')); NT = json.load(open(f'{R}/app/bible/nt/{b:02d}.json'))
MZ = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
err = []; warn = []
def jl(p):
    out = []
    if os.path.exists(p):
        for i, l in enumerate(open(p), 1):
            if not l.strip(): continue
            try: out.append(json.loads(l))
            except Exception as e: err.append(f'{p} {i}줄 JSON 오류: {e}')
    return out
JARGON = re.compile(r'꾸러미|후보|작업자|점검표|카리스|총괄|grchk|OSHB 분석으로 보면 후보')
FORM = re.compile(r'니팔|피엘|푸알|히필|호팔|히트파엘|칼(형| |\()|완료|미완료|와익톨|분사|부정사|명령형|청유|지시형|어간|수동|재귀|사역|능동|인칭|단수|복수')
OVER = re.compile(r'(미완료|와익톨)[^.。]{0,40}(영원히|영구히|끊임없이)')
# 기록
log = jl(f'{R}/notes7/gr/log/{bid}.jsonl'); ids = {k['id'] for k in pk['items']}
got = {o.get('cid') for o in log}
for i in sorted(ids - got): err.append(f'기록 없음: {i}')
for o in log:
    if o.get('do') not in ('vnfix', 'cardfix', 'card', 'tq', 'none'): err.append(f'기록 do 값 이상: {o}')
# vnfix
for o in jl(f'{R}/notes7/vnfix/{bid}.jsonl'):
    ms = (X.get(str(o.get('c')), {}).get('vn') or {}).get(str(o.get('v')), [])
    if not any(m.get('now') == o.get('now') for m in ms) and not any(m.get('he') == o.get('he') for m in ms):
        err.append(f"vnfix {o.get('c')}:{o.get('v')} now 가 지금 풀이와 안 맞음: {o.get('now')}")
    t = o.get('t', '')
    if not (180 <= len(t) <= 700): err.append(f"vnfix {o.get('c')}:{o.get('v')} 길이 {len(t)}(250~550자)")
    if not FORM.search(t): err.append(f"vnfix {o.get('c')}:{o.get('v')} 형태 근거 낱말이 없음")
    if JARGON.search(t): err.append(f"vnfix {o.get('c')}:{o.get('v')} 작업 말·이름: {JARGON.search(t).group()}")
    if OVER.search(t): warn.append(f"vnfix {o.get('c')}:{o.get('v')} 형태에서 영원·끊임없이를 끌어냄 — 근거 확인: {OVER.search(t).group()}")
    if not re.search(r'요[.)”’]?\s*$', t.strip()): err.append(f"vnfix {o.get('c')}:{o.get('v')} 해요체로 끝나지 않음")
# cardfix
for o in jl(f'{R}/notes7/cardfix/{bid}.jsonl'):
    c = NT.get(o.get('id'))
    if not c: err.append(f"cardfix 카드 없음: {o.get('id')}"); continue
    if o.get('old', '') not in json.dumps(c, ensure_ascii=False): err.append(f"cardfix old 가 카드에 글자 그대로 없음: {o.get('id')} {o.get('old','')[:30]}")
    if JARGON.search(o.get('new', '')): err.append(f"cardfix 작업 말·이름: {o.get('id')}")
    if OVER.search(o.get('new', '')): warn.append(f"cardfix {o.get('id')} 형태에서 영원·끊임없이를 끌어냄 — 근거 확인")
# 새 카드
cards = [o for o in log if o.get('do') == 'card']
for f in glob.glob(f'{R}/notes3/out/sw-{b:02d}-*.json'):
    o = json.load(open(f))
    if o.get('gr') != bid: continue
    c, v = o.get('c'), o.get('v'); txt = MZ[c - 1]['v'][v - 1] if c and v else ''
    if not o.get('term') or not any(o['term'] in line for line in txt.split('\n')): err.append(f"새 카드 {o.get('id')} term 이 본문 한 줄 안에 없음: {o.get('term')}")
    s = json.dumps(o, ensure_ascii=False)
    if JARGON.search(json.dumps({k: o.get(k) for k in ('title', 'core', 'body', 'deep', 'q')}, ensure_ascii=False)): err.append(f"새 카드 {o.get('id')} 작업 말·이름")
    if not FORM.search(s): err.append(f"새 카드 {o.get('id')} 형태 근거가 없음")
    if not any('OSHB' in (x.get('t') if isinstance(x, dict) else str(x)) for x in (o.get('src') or [])): err.append(f"새 카드 {o.get('id')} src 에 OSHB(WLC) 형태 분석이 없음")
n_new = sum(1 for f in glob.glob(f'{R}/notes3/out/sw-{b:02d}-*.json') if json.load(open(f)).get('gr') == bid)
if cards and n_new == 0: err.append(f'기록의 card {len(cards)}개인데 새 카드(gr:"{bid}" 표시) {n_new}개 — 새 카드에 "gr":"{bid}" 를 넣어 주세요')
print('오류', len(err)); [print(' -', e) for e in err[:40]]
if warn: print('확인할 것', len(warn)); [print(' ·', w) for w in warn[:20]]
