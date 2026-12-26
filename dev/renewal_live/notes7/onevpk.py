# 검증·처음 읽는 사람 꾸러미. python3 notes7/onevpk.py <시험 빌드 bible> ntw42001a [...]  → nt/onev/ntv42001a.json, nt/oner/ntr42001a.json
import json, re, sys, os, glob, random
R = '/home/claude/renewal'; N = f'{R}/notes7'; sys.path.insert(0, N); import srcsent, ulqa
O = sys.argv[1]
GEN = re.compile(r'모두|늘 |언제나|항상|같은 꼴|처음|유일|오직|한 번도|뿐이에요|뿐이고|에만|전부|하나도|결코|반드시|\d+번|\d+곳|한 번|두 번|세 번|네 번|모든 ')
MOT = re.compile(r'싶어|느꼈|느껴|두려워|부끄러|걱정|마음먹|결심|의심|실망|기대|원했|바랐|하려고|까닭|때문이|일부러|믿지 않')
FORM = re.compile(r'미완료|부정과거|아오리스트|완료|중간태|수동|가정법|명령|분사|부정사|현재')
BACK = re.compile(r'당시|시대|제사장|유대|로마|헤롯|미쉬나|요세푸스|관습|풍습|할례|율법|세기|살쯤|미터|나실|성소|제비')
def rows(k, f): p = f'{N}/nt/{k}/{f}.jsonl'; return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
random.seed(1226)
for fid in sys.argv[2:]:
    pk = json.load(open(f'{N}/nt/one/{fid}.json')); b, c = pk['b'], pk['c']; x, y = pk['맡은 절']; vf = 'ntv' + fid[3:]
    mz = json.load(open(f'{O}/mz/{b:02d}.json'))[c - 1]['v']; X = json.load(open(f'{O}/x/{b:02d}.json'))[str(c)]; D = json.load(open(f'{O}/nt/{b:02d}.json')); krv = json.load(open(f'{R}/app/bible/krv/{b:02d}.json'))[c - 1]
    ALL = {}
    for f in glob.glob(f'{O}/nt/*.json'): ALL.update(json.load(open(f)))
    own = [i for i in D if re.match(rf'n[tn]-{b:02d}-0*{c}-', i) and any(l[0] == i for v in range(x, y + 1) for l in X['ln'].get(str(v), []))]
    home = lambda i: int(i.split('-')[3][:3]) if i.startswith('nn') else None
    own = [i for i in own if home(i) is None or x <= home(i) <= y]
    led = {}
    for r in rows('led', fid): led.setdefault(r['sent'].strip(), []).append(r)
    todo = []; n = 0
    def add(kind, where, s, **k):
        global n; n += 1; todo.append(dict({'n': n, '갈래': kind, '자리': where, '문장': s}, **k))
    def scan(where, p):
        for s in srcsent.sentences(p):
            nm = srcsent.named({'bl': [{'it': [{'p': [s]}]}]})
            if nm:
                ev = [e for r in led.get(s.strip(), []) for e in r.get('근거') or []]
                add('이름', where, s, 근거=ev, **{'다시 열기': not ev or random.random() < .4 or any(e.get('자료') != '웹' for e in ev)})
            ks = [k for k, rx in (('일반화', GEN), ('속마음', MOT), ('꼴', FORM), ('배경', BACK)) if rx.search(s)]
            if re.search(r'\d+:\d+', s): ks.append('장절')
            if ks and not nm: add('·'.join(ks), where, s)
    for i in own:
        cd = D[i]; scan(i + ' 요점', cd.get('s') or '')
        for sec in cd.get('bl') or []:
            for it in sec.get('it') or []:
                for p in it.get('p') or []: scan(f'{i} {it.get("h") or "본문 해설"}', p)
    links = [{'v': v, '누른 말': l[1], 'card': l[0], '카드 제목': (ALL.get(l[0]) or {}).get('t'), '설명': l[3] if len(l) > 3 else ''} for v in range(x, y + 1) for l in X['ln'].get(str(v), [])]
    for l in links:
        if l['설명']: scan(f'{l["v"]}절 연결 설명 ‘{l["누른 말"]}’', l['설명'])
    vn = {v: [{k: z.get(k) for k in ('m', 'he', 'rd', 'gl', 'krv', 'was', 'now', 't', 'alt', 'pick') if z.get(k)} for z in X['vn'].get(str(v), [])] for v in range(x, y + 1) if X['vn'].get(str(v))}
    for v, zs in vn.items():
        for z in zs: scan(f'{v}절 절 풀이', z.get('t') or '')
    Q = rows('ulq', fid)
    for q in Q:
        if q.get('q'): add('물음', f'{q["v"]}절 ‘{q["term"]}’', q['q'], ans=q.get('ans'))
    out = {'id': vf, 'b': b, 'c': c, '맡은 절': [x, y], '본문': {v: mz[v - 1] for v in range(1, len(mz) + 1)}, '개역': {v: krv[v - 1] for v in range(x, y + 1)}, '본문 고침': rows('rev', fid) + rows('sub', fid),
           '절 풀이': vn, '카드': {i: D[i] for i in own}, '연결': links, '볼 것': todo}
    for d in ('onev', 'oner', 'vlog'): os.makedirs(f'{N}/nt/{d}', exist_ok=True)
    json.dump(out, open(f'{N}/nt/onev/{vf}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    S = ulqa._shown(mz, X['ln']); rd = []
    for v in range(x, y + 1):
        ls = []
        for l in S.get(v, []):
            cd = ALL.get(l[0]) or {}; w = l[3] if len(l) > 3 else ''
            ls.append({'밑줄': l[1], '맨 먼저': w or cd.get('s'), '그 아래': ([cd.get('t'), cd.get('s')] if w else []) + [p for sec in (cd.get('bl') or [])[:1] for it in sec['it'] for p in it.get('p') or []]})
        rd.append({'v': v, '본문': mz[v - 1], '누르면': ls})
    json.dump({'id': 'ntr' + fid[3:], '절': rd}, open(f'{N}/nt/oner/ntr{fid[3:]}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(vf, '카드', len(own), '볼 것', len(todo), '밑줄 있는 절', sum(1 for r in rd if r['누르면']), '/', y - x + 1, os.path.getsize(f'{N}/nt/onev/{vf}.json'), '바이트')
