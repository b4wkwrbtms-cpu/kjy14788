import json, re, sys, collections
B = '/home/claude/renewal/notes7/nt/'; f = sys.argv[1]
P = {r['n']: r for r in map(json.loads, filter(str.strip, open(B + f'wpk/{f}.jsonl')))}
O = [json.loads(l) for l in open(B + f'whyfix/{f}.jsonl') if l.strip()]; err = []; seen = collections.Counter(o.get('n') for o in O)
miss = [n for n in P if n not in seen]
if miss: err.append(f'빠진 줄 {miss[:20]} (모두 {len(miss)})')
for n, k in seen.items():
    if k > 1 or n not in P: err.append(f'n {n} 겹침/범위 밖')
for o in O:
    r = P.get(o.get('n'));  vd = o.get('verdict'); w = o.get('why') or ''; e = lambda s: err.append(f"n{o['n']} {r['c']}:{r['v']} ‘{r['term']}’ {s}")
    if not r: continue
    if vd not in ('맞음', '답씀', '밑줄옮김', '새카드', '뗌'): e('verdict 꼴'); continue
    if vd == '맞음':
        if re.search(r'카드|해설', r['why']): e('떠넘기는 why를 맞음으로 둠')
        continue
    if vd in ('새카드', '뗌') and not o.get('q'): e('q 없음')
    if vd == '뗌': continue
    if not 40 <= len(w) <= 230: e(f'why 길이 {len(w)}')
    for pat, s in ((r'카드|해설', '떠넘기는 말'), (r'습니다|입니다|합니다', '합쇼체'), (r'꾸러미|점검|작업|절 풀이', '작업 말'), (r'대비|흐름|결을|결이|분포', '뭉뚱그린 말'), (r'했다\.|이다\.(?!’|”)|된다\.(?!’|”)', '해요체 아님')):
        mm = re.search(pat, re.sub(r'[‘“][^’”]*[’”]', '', w) if s in ('해요체 아님', '합쇼체') else w)
        if mm: e(f'{s} "{mm.group(0)}"')
    src = json.dumps(r, ensure_ascii=False)
    for g in re.findall(r'[\u0370-\u03ff\u1f00-\u1fff]+', w):
        if g not in src: e(f'꾸러미에 없는 원어 {g}')
    for g in re.findall(r'(?<!\d)\d+:\d+', w):
        if g not in src and g != f"{r['c']}:{r['v']}": e(f'꾸러미에 없는 장:절 {g}')
    if vd == '밑줄옮김':
        t = o.get('term') or ''; vt = r['본문'][str(r['v'])]
        if not t or t not in vt: e(f'옮길 말이 본문에 없음 "{t}"')
print(dict(collections.Counter(o.get('verdict') for o in O)))
for x in err: print('오류', x)
print('오류', len(err))
