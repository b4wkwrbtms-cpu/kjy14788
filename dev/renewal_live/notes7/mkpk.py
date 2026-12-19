# 전권 훑기(시편 빼고): 장 묶음마다 자료 꾸러미를 만든다 → notes7/pk/{bid}.json, 계획 notes7/plan.json
# 쓰기: python3 notes7/mkpk.py            → 610묶음 전부 다시 만들고 plan.json 도 다시 씀
#       python3 notes7/mkpk.py sw0065 …   → 적은 묶음만 다시 만듦(plan.json 은 그대로). 묶음을 띄우기 직전에 돌린다.
# 12-07 보강: 작업자가 손으로 찾던 것을 미리 넣는다(freq·heb·vn·un·sw_also·keller·sermons·quote_check).
import json, re, os, sys, glob, collections
R = '/home/claude/renewal'; A = f'{R}/app/bible'; IVP = '/home/claude/private/ivp'
sys.path.insert(0, f'{R}/tools'); sys.path.insert(0, f'{R}/notes7')
import rev_chunks as rc
ONLY = set(a for a in sys.argv[1:] if a.startswith('sw'))
BN = json.load(open(f'{R}/book_names.json'))
VP = json.load(open(f'{IVP}/verse_pages.json'))
HEAD = {}
for f in sorted(glob.glob(f'{IVP}/pages/*.txt')):
    ls = [l.strip() for l in open(f).read().split('\n') if l.strip()]
    HEAD[int(f[-8:-4])] = re.sub(r'\s+', '', ls[0])[:14] if ls else ''
TITLE = {}; CORE = {}; SWCH = collections.defaultdict(list); SWALSO = collections.defaultdict(list)   # '책 c' → [[카드 id, 제목, 절, 그 카드의 자기 주소]]
for f in glob.glob(f'{R}/notes3/out/*.json'):
    try: o = json.load(open(f))
    except Exception: continue
    if o.get('link'): continue
    if 'b' not in o and re.match(r'^sw-\d\d-', str(o.get('id', ''))): o['b'] = int(o['id'][3:5])   # 쓰는 중인 카드에 b가 빠진 때
    TITLE[o['id']] = o.get('title', ''); CORE[o['id']] = str(o.get('core') or '')[:110]
    if str(o.get('id', '')).startswith('sw-'): SWCH[(o.get('b'), o.get('c'))].append([o['id'], o.get('v'), o.get('term', ''), o.get('title', ''), str(o.get('core') or '')[:110], [d.get('h') for d in o.get('deep') or [] if isinstance(d, dict)]])
    if str(o.get('id', '')).startswith('sw-'):
        for a in o.get('also') or []:
            m = re.match(r'^(\S+) (\d+):(\d+)', a) if isinstance(a, str) else None
            if m: SWALSO[(m.group(1), int(m.group(2)))].append([o['id'], o.get('title', ''), int(m.group(3)), f"{BN[o['b'] - 1]} {o['c']}:{o['v']}"])
try: KIDX = json.load(open('/home/claude/private/keller/idx.json'))
except Exception: KIDX = {'meta': {}, 'v': {}}
try: SMV = json.load(open(f'{A}/smv.json'))
except Exception: SMV = {}
MZ = {}; NT = {}
def mzb(b):
    if b not in MZ: MZ[b] = json.load(open(f'{A}/mz/{b:02d}.json'))
    return MZ[b]
def ntb(b):
    if b not in NT:
        try: NT[b] = json.load(open(f'{A}/nt/{b:02d}.json'))
        except Exception: NT[b] = {}
    return NT[b]
ALLTXT = None
def alltxt():
    global ALLTXT
    if ALLTXT is None:
        ALLTXT = re.sub(r'\s+', '', ' '.join(v for b in range(1, 67) for ch in mzb(b) for v in ch['v']))
        ALLTXT = re.sub(r'\([^)]{1,16}\)', '', ALLTXT) + ALLTXT   # 괄호 풀이를 뺀 글과 그대로인 글 둘 다
    return ALLTXT
STOP = {'853', '834', '3588', '5921', '413', '4480', '3605', '1961', '559', '3808', '2063', '2088', '1931', '859', '589', 'ὁ', 'καί', 'αὐτός', 'δέ', 'ἐν', 'εἰμί', 'εἰς', 'οὐ', 'ὅς', 'οὗτος', 'λέγω', 'ἐγώ', 'σύ', 'ὅτι', 'ἐκ', 'ἐπί', 'πρός', 'γάρ', 'μή', 'τις', 'διά', 'ἀπό', 'ἀλλά', 'πᾶς', 'ἵνα', 'τίς', 'ὡς', 'κατά', 'μετά', 'ἤ', 'οὖν', 'τε', 'εἰ', 'ἔχω', 'γίνομαι'}
def freq(b, c):
    """세 번 이상 되풀이되는 원어 기본형: [[횟수, 기본형(구약은 Strong 번호), 처음 나온 꼴, [원어 절 번호…]]]"""
    try: ch = rc.ochap(b, c)
    except Exception: return [], None
    cnt = collections.defaultdict(list); form = {}
    it = ch.items() if isinstance(ch, dict) else enumerate(ch, 1)
    n = 0
    for v, ws in it:
        n += 1
        for w in ws or []:
            lem = str(w[1]).split('/')[-1].strip().split(' ')[0] if b <= 39 else str(w[1])
            if not lem or lem in STOP or len(lem) < 2: continue
            cnt[lem].append(int(v)); form.setdefault(lem, w[0])
    out = [[len(vs), lem, form[lem], sorted(set(vs))] for lem, vs in sorted(cnt.items(), key=lambda x: -len(x[1])) if len(vs) >= 3]
    return out[:40], n
def quote_check(b, c, ids, cur, krv):
    """이 장에 걸린 기존 카드 속 따옴표 가운데 옛 본문 인용일 수 있는 것.
    ① 개역 이 장에는 있고 지금 성경 본문 어디에도 없는 짧은 말 ② 이 장 본문과 거의 같지만 글자가 다른 긴 인용."""
    out = []; seen = set(); T = alltxt()
    C = re.sub(r'\s+', '', cur); C0 = re.sub(r'\([^)]{1,16}\)', '', C); K = re.sub(r'\s+', '', krv)
    sh = {C0[i:i + 4] for i in range(len(C0) - 3)}
    for cid in ids:
        o = ntb(b).get(cid)
        if not isinstance(o, dict): continue
        txt = json.dumps([o.get(k) for k in ('s', 'bl', 'core', 'body', 'deep')], ensure_ascii=False)
        for m in re.finditer(r'[“‘]([^”’“‘]{3,60})[”’]', txt):
            q = re.sub(r'\s+', '', m.group(1)); q1 = q.rstrip('.,!?…')
            if not re.search(r'[가-힣]{2}', q) or (cid, q) in seen or q1 in C or q1 in C0: continue
            why = ''
            if len(q1) <= 14 and q1 in K: why = '개역 표현(지금 이 장 본문에는 없음)'
            elif len(q1) >= 10 and q1 not in T:
                g = [q1[i:i + 4] for i in range(len(q1) - 3)]
                if g and sum(x in sh for x in g) / len(g) >= 0.5: why = '이 장 본문과 비슷하나 다름'
            if why: seen.add((cid, q)); out.append([cid, m.group(1), why])
    return out[:25]
import dist as DIST
DIDX = json.load(open(f'{R}/notes7/dist_idx.json'))
MUST = []
try: MUST = [json.loads(l) for l in open(f'{R}/notes7/must.jsonl') if l.strip()]
except FileNotFoundError: pass
plan = []; cur = []; nv = 0
def flush():
    global cur, nv
    if cur: plan.append(cur); cur = []; nv = 0
for b in [x for x in range(1, 67) if x != 19]:
    mz = mzb(b)
    for c in range(1, len(mz) + 1):
        n = len(mz[c - 1]['v'])
        if cur and (cur[0][0] != b or nv + n > 62): flush()
        cur.append([b, c]); nv += n
    flush()
out = []; made = 0; XB = {}
for i, chs in enumerate(plan, 1):
    bid = f'sw{i:04d}'; out.append({'id': bid, 'chs': chs})
    if ONLY and bid not in ONLY: continue
    pk = {'id': bid, 'chapters': []}
    for b, c in chs:
        mz = mzb(b)[c - 1]
        if b not in XB: XB[b] = json.load(open(f'{A}/x/{b:02d}.json'))
        x = XB[b].get(str(c)) or {}
        try: krv = json.load(open(f'{A}/krv/{b:02d}.json'))[c - 1]
        except Exception: krv = []
        ln = x.get('ln') or {}; sp = x.get('sp') or {}; dg = x.get('dg') or {}; vn = x.get('vn') or {}
        kv = (KIDX.get('v', {}).get(f'{b}:{c}') or {}).get('v', {}); sv = (SMV.get(f'{b}:{c}') or {}).get('v', {})
        vs = []; ids = []
        for n, t in enumerate(mz['v'], 1):
            e = {'v': n, 'lines': t.split('\n')}
            if n <= len(krv): e['krv'] = krv[n - 1]
            if ln.get(str(n)):
                e['cards'] = [[l[0], l[1], TITLE.get(l[0], '') or (ntb(b).get(l[0]) or {}).get('t', '')] + ([] if l[0] in ids else [CORE.get(l[0]) or str((ntb(b).get(l[0]) or {}).get('s') or '')[:110]]) for l in ln[str(n)]]
                ids += [l[0] for l in ln[str(n)]]
            if sp.get(str(n)): e['sp'] = sp[str(n)]
            if dg.get(str(n)): e['dg'] = dg[str(n)]
            if vn.get(str(n)): e['vn'] = vn[str(n)]
            if kv.get(str(n)): e['keller'] = [[s, k, (KIDX['meta'].get(s) or {}).get('path', '')] for s, _, k in kv[str(n)]]
            if sv.get(str(n)): e['sermons'] = sorted({s for s, _ in sv[str(n)]})
            vs.append(e)
        pages = collections.Counter()
        for n in range(1, len(mz['v']) + 1):
            for p in VP.get(f'{b}:{c}:{n}', []): pages[p] += 1
        fq, hn = freq(b, c)
        ch = {'book': BN[b - 1], 'b': b, 'c': c, 'heads': mz.get('h', []), 'verses': vs,
              'ivp_pages': [[p, HEAD.get(p, ''), k] for p, k in sorted(pages.items())], 'freq': fq}
        if hn is not None and b <= 39 and hn != len(mz['v']): ch['heb'] = f'원어 자료의 절 수({hn})가 우리 본문({len(mz["v"])})과 달라요. freq·tqv·occ 의 절 번호는 히브리어 번호이니 낱말로 맞춰 옮기세요.'
        if x.get('un'): ch['un'] = [[u[0], (ntb(b).get(u[0]) or {}).get('t', ''), str((ntb(b).get(u[0]) or {}).get('s') or '')[:110]] for u in x['un']]
        prev = [z for cc in range(max(1, c - 4), c) for z in sorted(SWCH.get((b, cc), []), key=lambda q: (q[1] or 0)) if z[5]]   # 앞 네 장의 큰 새 카드
        if prev: ch['sw_prev'] = [[z[0], z[2], z[3], z[4], z[5]] for z in prev]
        here = sorted(SWCH.get((b, c), []), key=lambda q: (q[1] or 0))
        if here: ch['sw_here'] = [[z[0], z[1], z[2], z[3]] for z in here]
        if SWALSO.get((BN[b - 1], c)): ch['sw_also'] = sorted(SWALSO[(BN[b - 1], c)], key=lambda z: z[2])
        try: ch['dist'] = DIST.chapter(b, c, DIDX)
        except Exception: pass
        mu = [m for m in MUST if m['b'] == b and m['c'] == c]
        if mu: ch['must'] = mu
        qc = quote_check(b, c, list(dict.fromkeys(ids)), ' '.join(mz['v']), ' '.join(str(k) for k in krv))
        if qc: ch['quote_check'] = qc
        pk['chapters'].append(ch)
    json.dump(pk, open(f'{R}/notes7/pk/{bid}.json', 'w'), ensure_ascii=False); made += 1
if not ONLY: json.dump(out, open(f'{R}/notes7/plan.json', 'w'), ensure_ascii=False)
elif json.load(open(f'{R}/notes7/plan.json')) != out: print('주의: 계산한 계획이 plan.json 과 다름 — 본문 절 수가 바뀌었는지 확인')
print('묶음', len(out), '만든 꾸러미', made)
