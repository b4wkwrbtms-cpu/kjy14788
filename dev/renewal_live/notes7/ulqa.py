# 밑줄이 독자의 물음에 답하는지 보는 검사 (12-24, 마 16:4 '요나의 표적'에서 '요나'만 밑줄이던 일 뒤)
# 묶음: ntkqa 가 불러 씀(ntw42 부터 오류).   이미 끝난 책 훑기: python3 notes7/ulqa.py 40
import json, os, re, sys
R = '/home/claude/renewal'
def _rows(p): return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
def _shown(vs, LN):   # 앱(books/index.html markLine)과 같은 규칙: 화면에 보이는 밑줄 {절: [[id, 낱말, 갈래]]}
    done = set(); out = {}
    for v, t in enumerate(vs, 1):
        c = []
        for l in LN.get(str(v), []):
            w = l[3] if len(l) > 3 else ''
            if l[0] in done and (w.startswith('이 해설은 ') if w else 'home:' + l[0] in done): continue
            i = t.find(l[1])
            if i >= 0: c.append((i, -len(l[1]), l))
        end = 0; out[v] = []
        for i, n, l in sorted(c, key=lambda z: z[:2]):
            if i < end: continue
            end = i - n; done.add(l[0]); out[v].append(l)
            if len(l) < 4 or not l[3]: done.add('home:' + l[0])
    return out
def _split(vs, S):    # 이름에만 밑줄이 있고 바로 뒤 '의 ○○'까지 묶은 밑줄이 없는 곳
    r = []
    for v, ls in S.items():
        for l in ls:
            if l[2] not in ('person', 'place'): continue
            m = re.search(re.escape(l[1]) + r'의 [가-힣]+', vs[v - 1])
            if m: r.append((v, l[1], m.group(0)))
    return r
def _load(b, c):
    return json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))[c - 1]['v'], json.load(open(f'{R}/app/bible/x/{b:02d}.json')).get(str(c), {}).get('ln') or {}
def check(fid):
    m = re.match(r'ntw(\d\d)(\d{3})([a-z]?)$', fid)
    if not m or int(m[1]) in (40, 41): return [], []   # 12-26 구약도 봄
    b, c = int(m[1]), int(m[2]); vs, LN = _load(b, c); LN = json.loads(json.dumps(LN)); err = []; warn = []
    vs = list(vs)
    for kind in ('sub', 'rev'):
        for r in _rows(f'{R}/notes7/nt/{kind}/{fid}.jsonl'):
            if r.get('c') == c and r.get('old') and 'new' in r: vs[r['v'] - 1] = vs[r['v'] - 1].replace(r['old'], r['new'])
    for r in _rows(f'{R}/notes7/nt/unlink/{fid}.jsonl'):
        if r.get('c') == c: LN[str(r['v'])] = [l for l in LN.get(str(r['v']), []) if l[0] != r['id']]
    for i, r in enumerate(_rows(f'{R}/notes7/nt/new/{fid}.jsonl')):
        if r.get('c') != c: continue
        if r.get('link'):
            ls = LN.setdefault(str(r['v']), []); ex = next((l for l in ls if l[0] == r['link'] and l[1] == r['term']), None)
            if ex: ex[3:] = [r.get('why', '')]
            else: ls.append([r['link'], r['term'], 'hebrew', r.get('why', '')])
        else: LN.setdefault(str(r['v']), []).append([f'new{i}', r['term'], (r.get('card') or {}).get('k', 'hebrew')])
    for r in _rows(f'{R}/notes7/nt/new/{fid}.jsonl'):   # 12-24 떠넘기는 연결 설명 금지
        if r.get('link') and (not r.get('why') or re.search(r'카드|해설', r['why'])): err.append(f'{r["v"]}절 ‘{r["term"]}’ 연결 설명이 없거나 다른 카드로 떠넘김: 누른 말의 답을 써요')
    S = _shown(vs, LN); Q = _rows(f'{R}/notes7/nt/ulq/{fid}.jsonl'); have = {q.get('v') for q in Q}
    rng = [v['v'] for v in json.load(open(f'{R}/notes7/nt/kpk/{fid}.json'))['verses']]
    miss = [v for v in rng if vs[v - 1].strip() and v not in have]
    if miss: err.append(f'핵심 물음 표(nt/ulq)에 빠진 절 {miss}')
    for q in Q:
        if not q.get('q'): continue
        if not any(q.get('term') and (q['term'] == l[1]) for l in S.get(q['v'], [])):
            err.append(f'{q["v"]}절 물음 "{q["q"][:30]}"에 답하는 밑줄 "{q.get("term")}"이 화면에 안 보임(다른 밑줄에 가렸거나 같은 장 앞 절에 나온 카드인데 why 없음)')
    for v, w, ph in _split(vs, S): warn.append(f'{v}절 밑줄이 이름 "{w}"에만 있음: "{ph}"를 한 덩어리로 물을 말이면 전체에 밑줄')
    return err, warn
if __name__ == '__main__':
    b = int(sys.argv[1])
    for c in range(1, len(json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))) + 1):
        vs, LN = _load(b, c)
        for v, w, ph in _split(vs, _shown(vs, LN)): print(f'{c}:{v}', w, '→', ph)
