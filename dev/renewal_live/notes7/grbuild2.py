# 문법 근거 보충 2차(12-08 23시) — 상자 없는 자리까지. 본문 전체에서 기계로 후보를 뽑는다.
# 쓰기: python3 notes7/grbuild2.py 1 8   → notes7/gr/g2BBNN.json
# 종류
#   P 수동·재귀 대조: 니팔·푸알·호팔·칼 수동·니트파엘 동사가 있는데 우리말 수동 표지가 그 수보다 적은 절, 히트파엘(재귀·상호)이 있는 절
#   H 사역 대조: 살다·크다·많다·열매 맺다·죄짓다·쉬다의 히필인데 우리말에 사역 표지가 없는 절
#   E 강조 대명사: 1·2인칭 독립 대명사가 같은 인칭의 정동사와 함께 나오는 절(대명사를 굳이 넣어 힘주는 꼴인지)
#   B 보라(힌네): 힌네가 있는데 우리말에 '보라/보니/봐' 같은 말이 없는 절
#   L 엘로힘 복수 일치·하나님의 '우리': 엘로힘 바로 곁의 동사가 복수인 절, 창 1:26·3:22·11:7
import json, os, re, sys, collections
R = '/home/claude/renewal'; sys.path.insert(0, f'{R}/notes7')
import forms as F
b = int(sys.argv[1]); NB = int(sys.argv[2])
X = json.load(open(f'{R}/app/bible/x/{b:02d}.json')); NT = json.load(open(f'{R}/app/bible/nt/{b:02d}.json'))
MZ = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
O = f'/home/claude/bw/orig/{b:02d}'; inv = {(wc, wv): (kc, kv) for (kc, kv), (wc, wv) in F.VM.get(F.OSIS[b - 1], {}).items()}
KP = re.compile(r'(되었|되어|됐|돼|되다|되고|되는|되니|될|되리|되면|지다|져|졌|질|받았|받아|받은|받을|당했|당하|[히리기]었|[히리기]어|[히리기]고|[히리기]는|[히리기]니|[히리기]면|[히리기]다|[히리기]운|[히리기]인|열렸|닫혔|보였|들렸|뵈었|나타나)')
KC = re.compile(r'게 하|게 해|게 할|게 했|게 되|시키|시켜|살리|살려|늘리|늘려|불리|불려|키우|키워|크게|번성|쉬게|두었|두셨|두고')
HR = {'2421', '1431', '7235', '6509', '2398', '5117'}
GOD_WE = {(1, 1, 26), (1, 3, 22), (1, 11, 7)}
# 1차에서 이미 다룬 절
done1 = collections.defaultdict(list)
import glob
for f in glob.glob(f'{R}/notes7/gr/gr{b:02d}*.json'):
    pk = json.load(open(f)); lg = {}
    lp = f'{R}/notes7/gr/log/{pk["bid"]}.jsonl'
    if os.path.exists(lp):
        for l in open(lp): o = json.loads(l); lg[o['cid']] = o
    for k in pk['items']:
        o = lg.get(k['id'], {}); done1[(k['c'], k['v'])].append(f"{k['kind']}:{o.get('do', '?')}")
num = lambda s: re.sub(r'\D', '', s)
cands = []
for f in sorted(os.listdir(O)):
    c = int(f[:3]); d = json.load(open(f'{O}/{f}'))
    for v, ws in d.items():
        kc, kv = inv.get((c, int(v)), (c, int(v)))
        try: t = MZ[kc - 1]['v'][kv - 1]
        except Exception: continue
        segs = []
        for wi, w in enumerate(ws):
            for sg, lm in zip(w[2][1:].split('/'), str(w[1]).split('/')): segs.append((wi, sg, lm.strip(), w[0]))
        kinds = []
        pas = [x for x in segs if x[1].startswith('V') and len(x[1]) > 2 and x[1][1] in 'NPHQD']
        hit = [x for x in segs if x[1].startswith('V') and len(x[1]) > 2 and x[1][1] == 't']
        if (pas and len(KP.findall(t)) < len(pas)) or hit: kinds.append('P')
        if any(x[1].startswith('V') and len(x[1]) > 2 and x[1][1] == 'h' and num(x[2]) in HR for x in segs) and not KC.search(t): kinds.append('H')
        pr = [x for x in segs if x[1].startswith('Pp') and x[1][2] in '12']
        vb = [x for x in segs if x[1].startswith('V') and len(x[1]) > 4 and x[1][2] in 'piwqhj']
        if any(p[1][2] == y[1][3] for p in pr for y in vb): kinds.append('E')
        if any(num(x[2]) == '2009' for x in segs) and not re.search(r'보[라니세아았고]|봐|봤|보세|자,', t): kinds.append('B')
        el = [x[0] for x in segs if num(x[2]) == '430']
        if (b, kc, kv) in GOD_WE or any(abs(x[0] - e) <= 1 and x[1].startswith('V') and len(x[1]) > 5 and x[1][5] == 'p' for x in segs for e in el): kinds.append('L')
        if not kinds: continue
        cands.append(dict(c=kc, v=kv, kinds=kinds, text=t,
                          forms=[[w[0].replace('/', ''), F.he_label(w[2])] for w in ws if F.he_label(w[2]) or re.search(r'Pp[12]|2009', w[2] + str(w[1]))],
                          vn=[{x: m.get(x) for x in ('he', 'fm', 'now', 't') if m.get(x)} for m in (X.get(str(kc), {}).get('vn') or {}).get(str(kv), []) if m.get('fx') or m.get('ix')],
                          cards=[[l[0], NT[l[0]].get('t', '') if l[0] in NT else '', l[1]] for l in (X.get(str(kc), {}).get('ln') or {}).get(str(kv), [])],
                          done1=done1.get((kc, kv), [])))
for i, k in enumerate(cands): k['id'] = f'h{b:02d}-{i + 1:04d}'
bych = collections.defaultdict(list)
for k in cands: bych[k['c']].append(k)
chs = sorted(bych); per = len(cands) / NB; groups = [[]]; acc = 0
for c in chs:
    if acc >= per * len(groups) and len(groups) < NB: groups.append([])
    groups[-1].append(c); acc += len(bych[c])
for gi, g in enumerate(groups, 1):
    bid = f'g2{b:02d}{gi:02d}'; items = [k for c in g for k in bych[c]]
    json.dump({'bid': bid, 'b': b, 'chapters': g, 'items': items}, open(f'{R}/notes7/gr/{bid}.json', 'w'), ensure_ascii=False, indent=1)
    print(bid, f'{g[0]}~{g[-1]}장', len(items), dict(collections.Counter(x for k in items for x in k['kinds'])))
print('합계', len(cands), dict(collections.Counter(x for k in cands for x in k['kinds'])))
