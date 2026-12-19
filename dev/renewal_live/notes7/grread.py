# 헬라어를 한글 읽기 없이 쓴 곳 찾기: 괄호 밖에 그대로 나온 헬라어, 또는 괄호 안에 헬라어만 있고 바로 앞이 한글 읽기가 아닌 곳은 판단을 위해 따로 셈
import json, re, sys
GR = r'[\u0370-\u03FF\u1F00-\u1FFF]'
G = re.compile(GR + r'(?:[\u0370-\u03FF\u1F00-\u1FFF\s,·’\'ʼ]*' + GR + r')?')
def bare(p):
    out = []
    for m in G.finditer(p):
        depth = p[:m.start()].count('(') - p[:m.start()].count(')')
        if depth <= 0: out.append(m.group(0))
    return out
def card_bare(cd):
    r = []
    for s in cd.get('bl') or []:
        for it in s.get('it') or []:
            for p in it.get('p') or []:
                for g in bare(p): r.append((it.get('h') or s['s'], g, p))
    return r
if __name__ == '__main__':
    b = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    d = json.load(open(f'/home/claude/renewal/app/bible/nt/{b:02d}.json'))
    n = 0; cs = {}
    for k, c in d.items():
        if not (k.startswith(f'nt-{b}') or k.startswith(f'nn-{b:02d}')): continue
        r = card_bare(c)
        if r: cs[k] = r; n += len(r)
    print('괄호 밖 헬라어', n, '카드', len(cs))
    for k, r in list(cs.items())[:8]: print(k, [x[1] for x in r][:5])
