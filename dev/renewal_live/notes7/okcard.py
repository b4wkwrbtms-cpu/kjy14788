# 검증을 마친 장(verified.json)의 카드·절 풀이를 원어 낱말로 찾아 준다. 12-27 사용자: "검증 끝난 것들은 그렇게 응용하기로 했잖아"
#  python3 okcard.py mk 책 장 [책 장 …]  → nt/probe/okBBCCC.txt (그 장 절마다: 같은 원어를 이미 풀어 둔 검증된 카드·절 풀이)
#  python3 okcard.py w H1234              → 그 원어를 푼 검증된 카드·절 풀이 모두
#  python3 okcard.py t 우리말낱말          → 제목·요점에 그 말이 든 검증된 카드
#  python3 okcard.py c 카드id              → 카드 전문
import json, glob, re, sys, signal, collections, unicodedata, os
signal.signal(signal.SIGPIPE, signal.SIG_DFL)
R = '/home/claude/renewal'; N = f'{R}/notes7'; OR = '/home/claude/bw/orig'; A = f'{R}/app/bible'
V = json.load(open(f'{N}/nt/verified.json')); BN = json.load(open(f'{R}/tools/book_names.json'))
nz = lambda s: re.sub(r'[^א-ת\u0370-\u03ff]', '', ''.join(ch for ch in unicodedata.normalize('NFD', s or '') if not unicodedata.combining(ch)).lower())
NT = {}
for f in glob.glob(f'{A}/nt/*.json'): NT.update(json.load(open(f)))
def orig(b, c):
    # 히브리어 절 번호가 우리와 다른 장(레 5:20–26=우리 6:1–7 등)은 forms.words 로 우리 절 번호에 맞춘다(12-29)
    import forms
    n = len(json.load(open(f'{A}/mz/{b:02d}.json'))[c - 1]['v'])
    return {str(v): forms.words(b, c, v) for v in range(1, n + 1)}
def vs(o, v): return (o.get(str(v)) or []) if isinstance(o, dict) else (o[v - 1] if v <= len(o) else [])
lem = lambda w: str(w[1]).split('/')[-1].strip() if '/' in str(w[1]) and str(w[1]).split('/')[-1].strip()[:1].isdigit() else str(w[1])
CARD = {}; IDX = collections.defaultdict(list); VN = collections.defaultdict(list)
for bb, chs in V.items():
    b = int(bb); X = json.load(open(f'{A}/x/{b:02d}.json'))
    for cc in chs:
        ch = X.get(cc); c = int(cc)
        if not ch: continue
        o = orig(b, c)
        for v, ls in sorted((ch.get('ln') or {}).items(), key=lambda t: int(t[0])):
            sur = collections.defaultdict(set)
            for w in vs(o, int(v)): sur[nz(w[0])].add(lem(w))
            for l in ls:
                i = l[0]
                if not (re.match(rf'(ot|sw|nt|nn)-{b:02d}-0*{c}-', i) or i.startswith('bg-')): continue
                if i not in CARD: CARD[i] = (b, c, int(v), l[1])
                if i.startswith('bg-'): continue
                cd = NT.get(i) or {}
                for t in cd.get('tm') or []:
                    ps = [p for p in re.split(r'[\s,·…־]+', t[0]) if nz(p)]
                    if len(ps) > 2: continue          # 긴 구절 속 낱말은 그 낱말을 푼 카드가 아니에요
                    for p in ps:
                        for L in sur.get(nz(p), ()):
                            if i not in [e[0] for e in IDX[L]]: IDX[L].append((i, t[1] + ' ' + t[2]))
        for v, ns in (ch.get('vn') or {}).items():
            sur = collections.defaultdict(set)
            for w in vs(o, int(v)): sur[nz(w[0])].add(lem(w))
            for g in ns:
                for p in re.split(r'[\s,·…־]+', g.get('he') or ''):
                    for L in sur.get(nz(p), ()):
                        VN[L].append((b, c, int(v), g.get('rd', ''), (g.get('t') or '')))
def cnt():
    p = f'{N}/nt/_lemcnt.json'
    if os.path.exists(p): return json.load(open(p))
    C = collections.Counter()
    for f in glob.glob(f'{OR}/*/*.json'):
        o = json.load(open(f)); it = o.values() if isinstance(o, dict) else o
        for ws in it:
            for w in ws: C[lem(w)] += 1
    json.dump(C, open(p, 'w')); return C
def line(i, extra=''): cd = NT.get(i) or {}; b, c, v, t = CARD[i]; return f"{i} | {BN[b-1]} {c}:{v} ‘{t}’ | {cd.get('t')} | {(cd.get('s') or '')[:110]}" + (f' | {extra}' if extra else '')
if __name__ == '__main__':
    m, a = sys.argv[1], sys.argv[2:]
    if m == 'c': print(json.dumps(NT.get(a[0]), ensure_ascii=False, indent=1))
    elif m == 't':
        for i in CARD:
            cd = NT.get(i) or {}
            if a[0] in (cd.get('t') or '') + (cd.get('s') or ''): print(line(i))
    elif m == 'w':
        for k in [x for x in set(IDX) | set(VN) if x == a[0] or re.sub(r'^H0*', '', x) == re.sub(r'^H0*', '', a[0])]:
            for i, g in IDX[k]: print(line(i, g))
            for b, c, v, rd, t in VN[k]: print(f'절 풀이 {BN[b-1]} {c}:{v} | {rd} | {t}')
    elif m == 'mk':
        C = cnt()
        for b, c in zip(map(int, a[0::2]), map(int, a[1::2])):
            o = orig(b, c); n = len(o); out = []; done = set(); k = 0
            for v in range(1, n + 1):
                L = []
                for w in vs(o, v):
                    q = lem(w)
                    if q in done or C.get(q, 0) > 250: continue
                    cs = [e for e in IDX.get(q, [])][:3]; ns = sorted(VN.get(q, []), key=lambda r: (r[0] != b, r[0], r[1]))[:2]
                    if not cs and not ns: continue
                    done.add(q); k += 1
                    L.append(f'- {w[0]} {q} ({C.get(q)}번): ' + '; '.join([f"{i} {BN[CARD[i][0]-1]} {CARD[i][1]}:{CARD[i][2]} 「{(NT[i].get('t') or '')[:34]}」" for i, g in cs[:2]] + [f'절 풀이 {BN[y[0]-1]} {y[1]}:{y[2]} {y[3][:16]}' for y in ns[:1]]))
                if L: out.append(f'## 원어 {v}절\n' + '\n'.join(L))
            p = f'{N}/nt/probe/ok{b:02d}{c:03d}.txt'; open(p, 'w').write('\n'.join(out)); print(p, '낱말', k, '글자', len('\n'.join(out)))
