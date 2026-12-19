# 문법 근거 보충(12-08 사용자) — 한 권의 후보를 기계로 뽑아 묶음 꾸러미(notes7/gr/grBBNN.json)로 나눈다.
# 쓰기: python3 notes7/grbuild.py 1 10      → 창세기 후보를 10묶음으로
# 후보 종류
#   V 태 어긋남: 고친 곳(fx) 동사인데 우리말의 능동·수동과 원어 어간의 능동·수동이 엇갈려 보이는 곳
#   N 근거 보충: 고친 곳 동사인데 풀이에 문법 근거가 없는 곳(형태가 번역을 정했는지 작업자가 판단)
#   S 어간 바뀜: 같은 뿌리가 가까운 절(5절 안)에서 능동↔수동·재귀로 어간을 바꿔 되풀이되는 곳
#   I 독립 부정사 구문: 같은 동사의 독립 부정사 + 정동사(강조·지속 등)
#   O 과잉 해석 점검: 카드·풀이가 형태(미완료·완료·분사·어간)에서 계속·영원·강조 등을 끌어낸 문장
import json, os, re, sys, glob, collections
R = '/home/claude/renewal'; sys.path.insert(0, f'{R}/notes7')
import forms as F, charis as CH
b = int(sys.argv[1]); NB = int(sys.argv[2])
X = json.load(open(f'{R}/app/bible/x/{b:02d}.json')); NT = json.load(open(f'{R}/app/bible/nt/{b:02d}.json'))
MZ = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
G = re.compile(r'니팔|피엘|푸알|히필|호팔|히트파엘|칼 |칼\(|칼형|능동|수동|재귀|사역|완료|미완료|와익톨|분사|부정사|명령형|청유|지시형|어간|태\b|시제')
KPASS = re.compile(r'(되었|되어|됐|돼|되다|되고|되는|되니|지다|져|졌|받았|받아|받은|당했|당하|[히리기]었|[히리기]다\b)')
PST = {'니팔', '푸알', '호팔', '칼 수동', '니트파엘', '프일', '이트파알', '히트파알', '이트프엘'}
PAS = set('NPHQDu')
cands = []
def add(kind, c, v, **kw):
    cands.append(dict(kind=kind, c=int(c), v=int(v), **kw))
# V, N
for c, ch in X.items():
    for v, ms in (ch.get('vn') or {}).items():
        for m in ms:
            if not m.get('fx') or not m.get('fm'): continue
            stem = m['fm'].split('(')[0].split(' · ')[0]
            if stem == '아람어': stem = m['fm'].split(' · ')[1].split('(')[0]
            kp = bool(KPASS.search(m.get('now', ''))); hp = stem in PST
            if kp != hp: add('V', c, v, he=m['he'], now=m['now'])
            elif not G.search(m.get('t', '')): add('N', c, v, he=m['he'], now=m['now'])
# S, I
O = f'/home/claude/bw/orig/{b:02d}'
inv = {}   # WLC 번호 → 한글 번호
for (kc, kv), (wc, wv) in F.VM.get(F.OSIS[b - 1], {}).items(): inv[(wc, wv)] = (kc, kv)
for f in sorted(os.listdir(O)):
    c = int(f[:3]); d = json.load(open(f'{O}/{f}')); occ = collections.defaultdict(list)
    for v, ws in d.items():
        vs = []
        for w in ws:
            for sg, lm in zip(w[2][1:].split('/'), str(w[1]).split('/')):
                if sg.startswith('V') and len(sg) > 2: occ[lm.strip()].append((int(v), sg[1], w[0])); vs.append((lm.strip(), sg[2], w[0]))
        for lm, cj, wd in vs:
            if cj == 'a' and any(l2 == lm and c2 != 'a' for l2, c2, _ in vs):
                kc, kv = inv.get((c, int(v)), (c, int(v))); add('I', kc, kv, he=wd); break
    for lm, L in occ.items():
        L.sort(); done = False
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                if L[j][0] - L[i][0] > 5: break
                a, z = L[i][1], L[j][1]
                if a != z and ((a in PAS) != (z in PAS)) and {a, z} != {'v', 't'}:
                    kc, kv = inv.get((c, L[i][0]), (c, L[i][0])); kc2, kv2 = inv.get((c, L[j][0]), (c, L[j][0]))
                    add('S', kc, kv, he=f'{L[i][2]} ({kc}:{kv}) ↔ {L[j][2]} ({kc2}:{kv2})', root=lm); done = True; break
            if done: break
# O
P = re.compile(r'(미완료|완료형|와익톨|분사|부정사|니팔|피엘|히필|히트파엘|시제|어간)'); Q = re.compile(r'계속|지속|영원|영구|반복|끊임없|멈추지|강조')
for c, ch in X.items():
    for v, ms in (ch.get('vn') or {}).items():
        for m in ms:
            t = m.get('t', '')
            for mm in P.finditer(t):
                w = t[max(0, mm.start() - 80):mm.end() + 120]
                if Q.search(w): add('O', c, v, where='vn', now=m.get('now') or m.get('he'), hit=w); break
seen = set()
for c, ch in X.items():
    for v, ls in (ch.get('ln') or {}).items():
        for l in ls:
            cid = l[0]
            if cid in seen or cid not in NT: continue
            seen.add(cid); t = json.dumps(NT[cid], ensure_ascii=False)
            for mm in P.finditer(t):
                w = t[max(0, mm.start() - 80):mm.end() + 120]
                if Q.search(w): add('O', c, v, where='card', card=cid, hit=w); break
# 절 정보 붙이기
IVP = {}
for p in glob.glob('/home/claude/private/ivp/pages/*.txt'): IVP[p] = open(p).read()
BN = '창출레민신'[b - 1] if b <= 5 else ''
for i, k in enumerate(cands):
    c, v = k['c'], k['v']
    k['id'] = f"g{b:02d}-{i + 1:04d}"
    vt = MZ[c - 1]['v']; k['text'] = vt[v - 1] if v - 1 < len(vt) else ''
    k['forms'] = [[w[0].replace('/', ''), F.he_label(w[2]) if b <= 39 else F.gr_label(w[2], w[1])] for w in F.words(b, c, v)]
    k['forms'] = [x for x in k['forms'] if x[1]]
    ch = X.get(str(c), {})
    k['vn'] = [{x: m.get(x) for x in ('he', 'rd', 'fm', 'was', 'now', 't') if m.get(x)} for m in (ch.get('vn') or {}).get(str(v), []) if m.get('fx') or m.get('ix')]
    k['cards'] = [[l[0], NT[l[0]].get('t', '') if l[0] in NT else '', l[1]] for l in (ch.get('ln') or {}).get(str(v), [])]
    k['charis'] = [[os.path.basename(f), kd, h] for f, kd, h, n in CH.find(b, c, v)[:5]]
    pat = re.compile(rf'{BN}\s?{c}:{v}(?!\d)') if BN else None
    k['ivp'] = sorted([os.path.basename(p)[:-4] for p, t in IVP.items() if pat and pat.search(t)])[:6]
# 장 단위로 묶어 고르게 나누기
bych = collections.defaultdict(list)
for k in cands: bych[k['c']].append(k)
chs = sorted(bych); tot = len(cands); per = tot / NB; groups = [[]]; acc = 0
for c in chs:
    if acc >= per * len(groups) and len(groups) < NB: groups.append([])
    groups[-1].append(c); acc += len(bych[c])
os.makedirs(f'{R}/notes7/gr', exist_ok=True)
for gi, g in enumerate(groups, 1):
    bid = f'gr{b:02d}{gi:02d}'
    items = [k for c in g for k in sorted(bych[c], key=lambda x: (x['v'], x['kind']))]
    vol = {c: next((x[2] for x in CH.VOL.get(b, []) if x[0] <= c <= x[1]), '') for c in g}
    json.dump({'bid': bid, 'b': b, 'chapters': g, 'charis_dir': {str(c): f'/home/claude/private/charis/{v}' for c, v in vol.items()},
               'items': items}, open(f'{R}/notes7/gr/{bid}.json', 'w'), ensure_ascii=False, indent=1)
    print(bid, f'{g[0]}~{g[-1]}장', len(items), dict(collections.Counter(k['kind'] for k in items)))
print('합계', tot, dict(collections.Counter(k['kind'] for k in cands)))
