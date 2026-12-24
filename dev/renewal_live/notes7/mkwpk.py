# 다른 절 카드로 이어 둔 밑줄 점검 꾸러미 (12-24). python3 notes7/mkwpk.py <bible 폴더>
import json, re, sys
A = sys.argv[1]; R = '/home/claude/renewal/notes7/nt/wpk/'
PASS = re.compile(r'카드(에서|가|를|로|와|도|는)|해설(이|에서|에)|읽어요|다뤄요|이어(져| 읽)|걸린')
rows = []
for b in (40, 41):
    n = json.load(open(f'{A}/nt/{b}.json')); x = json.load(open(f'{A}/x/{b}.json')); m = json.load(open(f'{A}/mz/{b}.json'))
    for c in sorted(x, key=int):
        V = m[int(c) - 1]['v']
        for v in sorted(x[c].get('ln') or {}, key=int):
            for l in x[c]['ln'][v]:
                cd = n.get(l[0]) or {}
                if re.search(rf' {c}:{v}(?!\d)', cd.get('l') or ''): continue
                w = l[3] if len(l) > 3 else ''
                if not w and l[2] in ('person', 'place'): continue
                P = [p for bl in cd.get('bl') or [] for i in bl['it'] for p in (i.get('p') or [])]
                here = f'마태복음 {c}' if b == 40 else f'마가복음 {c}'
                same = (cd.get('l') or '').startswith(here + ':')
                stem = [t[:2] for t in re.findall(r'[가-힣]{2,}', l[1])][:4]
                sc = lambda p: 4 * bool(re.search(rf'(?<!\d){c}:{v}(?!\d)', p)) + 4 * bool(same and re.search(rf'(?<![\d:]){v}절', p)) + sum(t in p for t in stem)
                pick = sorted(range(len(P)), key=lambda i: (-sc(P[i]), i)); lim = 1100 if (w and PASS.search(w)) else 0
                use = []; k = 0
                for i in pick:
                    if sc(P[i]) == 0 and use: break
                    if k + len(P[i]) > lim: break
                    use.append(i); k += len(P[i])
                vi = int(v); ctx = {str(j): V[j - 1].replace('\n', ' ') for j in range(max(1, vi - 1), min(len(V), vi + 1) + 1)}
                vn = ' / '.join(t.get('t', '') for t in ((x[c].get('vn') or {}).get(v) or []))[:400] if (w and PASS.search(w)) else ''
                rows.append({'b': b, 'c': int(c), 'v': vi, 'id': l[0], 'term': l[1], 'why': w, '떠넘김': bool(w and PASS.search(w)), '본문': ctx, '카드': {'자리': cd.get('l'), '제목': cd.get('t'), '요약': cd.get('s'), '관련 문단': [P[i] for i in sorted(use)]}, '절 풀이': vn})
W = [len(json.dumps(r, ensure_ascii=False)) for r in rows]; N = 8; tot = sum(W); out = [[]]; k = 0
for r, w in zip(rows, W):
    if k > tot / N * len(out) and len(out) < N: out.append([])
    out[-1].append(r); k += w
for i, o in enumerate(out, 1):
    for j, r in enumerate(o, 1): r['n'] = j
    open(R + f'wf{i}.jsonl', 'w').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in o) + '\n')
    print(f'wf{i}', len(o), '떠넘김', sum(r['떠넘김'] for r in o), f"{o[0]['b']} {o[0]['c']}:{o[0]['v']}~{o[-1]['b']} {o[-1]['c']}:{o[-1]['v']}", sum(len(json.dumps(r, ensure_ascii=False)) for r in o))
