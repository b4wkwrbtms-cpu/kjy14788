# 신약 장 쓰기 꾸러미 한 개로(12-26). python3 notes7/onepk.py 42 1 a:1-25 b:26-56 c:57-80
# 작업자는 nt/one/{묶음}.json 하나만 읽는다. rpk·kpk 의 부분 사본은 옛 검사기(ntrqa·ntkqa)용.
import json, sys, os, re, subprocess, glob, collections
R = '/home/claude/renewal'; N = f'{R}/notes7'; sys.path.insert(0, N)
b, c = int(sys.argv[1]), int(sys.argv[2]); parts = [(p.split(':')[0], *map(int, p.split(':')[1].split('-'))) for p in sys.argv[3:]]
base = f'ntw{b}{c:03d}'
subprocess.run(['python3', f'{N}/ntwpk.py', str(b), str(c)], check=True); subprocess.run(['python3', f'{N}/ntbpk.py', 'i', str(b), str(c)], check=True)
rp = json.load(open(f'{N}/nt/rpk/{base}.json')); kp = json.load(open(f'{N}/nt/kpk/{base}.json')); ip = json.load(open(f'{N}/nt/bpk/nti{b}{c:03d}.json'))
mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json')); whole = {str(i + 1): t for i, t in enumerate(mz[c - 1]['v'])}
assert sorted(v for _, x, y in parts for v in range(x, y + 1)) == list(range(1, len(whole) + 1)), '절이 빠지거나 겹침'
import dist, forms as FM
O = '/home/claude/bw/orig'
LK = collections.defaultdict(list)
for f in sorted(os.listdir(f'{O}/{b:02d}')):
    for v, ws in json.load(open(f'{O}/{b:02d}/{f}')).items():
        for w in ws:
            l = dist.lem(b, w)
            if l: LK[l].append(f'{int(f[:3])}:{v}')
ALL = {}
for f in glob.glob(f'{R}/app/bible/nt/*.json'): ALL.update(json.load(open(f)))
idx = json.load(open(dist.IDX))['nt']
part_of = {v: n for n, x, y in parts for v in range(x, y + 1)}
occ = collections.defaultdict(list)
for v in range(1, len(whole) + 1):
    for w in FM.words(b, c, v):
        l = dist.lem(b, w)
        if l: occ[l].append(v)
rep = []
for l, vs in occ.items():
    ps = collections.Counter(part_of[v] for v in vs)
    if len(vs) >= 3 or (len(vs) >= 2 and len(ps) > 1): rep.append({'원어 기본형': l, '횟수': len(vs), '절': vs, '주인': max(sorted(ps), key=lambda k: ps[k])})
rep.sort(key=lambda r: -r['횟수'])
notable = {}
for r in subprocess.run(['python3', f'{N}/dist.py', str(b), str(c)], capture_output=True, text=True).stdout.splitlines():
    try: a = eval(r)
    except Exception: continue
    notable[a[0]] = a
def first(e): return next((v for v in (int(m) for z in e['절'] for m in re.findall(rf'{c}:(\d+)', z)) if v >= 1), 1)   # 스캔 오독 '1:0' 건너뜀
# 12-26 밤(사용자 "원어가 같은 단어인 경우 … 겹치는 경우 더 빨리 설명할 수 있을 거 아니야. 해설들이나 지역들도 마찬가지고"): 이 책 앞 장에서 이미 쓴 카드를 원어 기본형으로 찾아 꾸러미에 넣는다
import unicodedata as _ud
_nz = lambda z: _ud.normalize('NFC', re.sub(r'[^\w]', '', z)).lower()
PREV = []; PREVL = collections.defaultdict(list)
_x = json.load(open(f'{R}/app/bible/x/{b:02d}.json')); _nt = json.load(open(f'{R}/app/bible/nt/{b:02d}.json'))
VERALL = json.load(open(f'{N}/nt/verified.json'))   # 12-26 사용자: "검증을 다 마친 오류가 없는 카드 한에서만" / 마태·마가도 검증을 마쳤으니 재료
VER = VERALL.get(str(b), {})
for bb in sorted((int(k) for k in VERALL), key=lambda k: (k != b, k)):   # 같은 책 먼저
    _x = json.load(open(f'{R}/app/bible/x/{bb:02d}.json')); _nt = json.load(open(f'{R}/app/bible/nt/{bb:02d}.json')); _bn = json.load(open(f'{R}/book_names.json'))[bb - 1]
    for cc in sorted(int(k) for k in VERALL[str(bb)]):
        if bb == b and cc >= c: continue
        if str(cc) not in _x: continue
        _o = json.load(open(f'{O}/{bb:02d}/{cc:03d}.json')); _seen = set()
        for vv, ls in sorted((_x[str(cc)].get('ln') or {}).items(), key=lambda t: int(t[0])):
            for l_ in ls:
                cid = l_[0]
                if cid in _seen or (len(l_) > 3 and l_[3]) or not cid.startswith((f'nn-{bb:02d}-{cc:03d}', f'nt-{bb:02d}-{cc:02d}')): continue
                _seen.add(cid); cd = _nt.get(cid) or {}
                e = {'카드 id': cid, '절': f'{_bn} {cc}:{vv}', '밑줄 말': l_[1], '제목': cd.get('t', ''), '요점': cd.get('s', '') if bb == b else cd.get('s', '')[:80]}   # 다른 책 카드는 요점 앞머리만(전문은 card.py <id>)
                if bb == b: PREV.append({k: e[k] for k in ('카드 id', '절', '밑줄 말', '제목')})
                sur = {_nz(w[0]): w[1] for w in _o.get(str(vv), [])}
                for t_ in cd.get('tm') or []:
                    for piece in re.split(r'[\s,·…]+', t_[0]):
                        lm = sur.get(_nz(piece)) or next((l for l in occ if _nz(l) == _nz(piece)), None)
                        if lm and e not in PREVL[lm]: PREVL[lm].append(e)
for n, x, y in parts:
    fid = base + n; rng = range(x, y + 1)
    r2 = json.loads(json.dumps(rp)); r2['id'] = fid; r2['부분'] = n; r2['chapters'][0]['verses'] = [v for v in r2['chapters'][0]['verses'] if v['v'] in rng]
    json.dump(r2, open(f'{N}/nt/rpk/{fid}.json', 'w'), ensure_ascii=False)
    k2 = json.loads(json.dumps(kp)); k2['id'] = fid; k2['verses'] = [v for v in k2['verses'] if v['v'] in rng]
    ids = [cd['id'] for v in k2['verses'] for cd in v['밑줄 카드']]; k2['이 장 카드 전문'] = {i: k for i, k in kp['이 장 카드 전문'].items() if i in ids and re.match(rf'n[tn]-{b:02d}-0*{c}-', i)}
    json.dump(k2, open(f'{N}/nt/kpk/{fid}.json', 'w'), ensure_ascii=False)
    vs = r2['chapters'][0]['verses']
    for v in vs:
        for cd in v['밑줄 카드']:
            cd['요점'] = (ALL.get(cd['id']) or {}).get('s'); cd['이 장 카드'] = cd['id'] in k2['이 장 카드 전문']; cd.pop('이 책 카드', None)
    lu = {}
    for l, w in occ.items():
        here = [v for v in w if v in rng]
        if not here: continue
        t = idx.get(l) or {}; tot = t.get('n', 0); la = (t.get('b') or {}).get('42', 0) + (t.get('b') or {}).get('44', 0)
        if l in notable: lu[l] = {'절': here, '눈에 띄는 까닭': notable[l][4], f'{kp["book"]}에서 나오는 곳': LK[l][:14]}
        elif 2 <= len(LK[l]) <= 14 and tot and la / tot >= .5: lu[l] = {'절': here, '눈에 띄는 까닭': [f'신약 {tot}번 가운데 누가·사도행전에 {la}번'], f'{kp["book"]}에서 나오는 곳': LK[l][:14]}
    pk = {'id': fid, 'b': b, 'c': c, '책': kp['book'], '맡은 절': [x, y], '다른 부분': {base + m: [p, q] for m, p, q in parts if m != n},
          '장 전체 본문': whole, '절마다': vs, '이 장 카드 전문(모든 문단을 보고 고칠 것)': k2['이 장 카드 전문'],
          'IVP 대목': [e for e in ip['IVP 대목'] if first(e) in rng],
          '되풀이 원어(주인이 카드를 씀)': [r for r in rep if any(v in rng for v in r['절'])], '눈에 띄는 낱말': lu,
          '켈러 원고에서 이 장을 다룬 곳': [h for h in kp['켈러 원고에서 이 장을 다룬 곳'] if h['절'] is None or h['절'] in rng],
          '장진명·유기성 설교에서 이 장을 다룬 곳': [h for h in kp['장진명·유기성 설교에서 이 장을 다룬 곳'] if h['절'] is None or h['절'] in rng]}
    STOP = {'ὁ', 'καί', 'δέ', 'αὐτός', 'ἐν', 'εἰμί', 'εἰς', 'οὗτος', 'ὅς', 'ἐπί', 'πρός', 'ὅτι', 'ἐκ', 'σύ', 'ἐγώ', 'γάρ', 'μή', 'οὐ', 'τις', 'πᾶς', 'ἀπό', 'κατά', 'μετά', 'διά', 'ὡς', 'ἵνα'}
    pk['앞 장에서 이미 풀이한 원어(같은 뜻이면 새로 쓰지 말고 이 카드에 이음)'] = [{'원어 기본형': l, '이 부분의 절': sorted({v for v in occ[l] if v in rng}), '앞 장 카드': [e_ for e_ in PREVL[l] if e_['절'].startswith(kp['book'])][:3] + [e_ for e_ in PREVL[l] if not e_['절'].startswith(kp['book'])][:2]} for l in occ if l in PREVL and l not in STOP and any(v in rng for v in occ[l])]
    pk['이 책 앞 장 카드 목록(주제가 겹치면 이음)'] = PREV
    _vid = tuple(p_ for bb_ in VERALL for cc_ in VERALL[bb_] for p_ in (f'nn-{int(bb_):02d}-{int(cc_):03d}', f'nt-{int(bb_):02d}-{int(cc_):02d}'))
    for v_ in vs:
        for k_ in v_.get('밑줄 카드') or []:
            if isinstance(k_, dict) and k_.get('id'): k_['검증 마침'] = bool(_vid) and k_['id'].startswith(_vid)
    # 12-26 밤: 서재(로컬 주석)에서 그 절을 다룬 글의 앞머리. 전문은 python3 seojae.py v 책 장 절 --full --w 작품
    import seojae as SJ
    sj = {}
    for v_ in rng:
        got = []
        for w_ in SJ.works():
            for e_ in SJ.notes(w_, b, c, v_):
                if e_['v1'] != v_ and not (e_['v1'] < v_ and v_ == rng[0]): continue   # 여러 절 묶음은 첫 절에만
                t_ = re.sub(r'\s+', ' ', e_['text']).strip()
                got.append({'작품': w_, '부르는 이름': SJ.WHO[w_][0], '절': f"{e_['v1']}" + (f"–{e_['v2']}" if (e_.get('v2') or e_['v1']) != e_['v1'] else ''), '길이': len(t_), '앞머리': t_[:160]}) if len(t_) >= 60 else None
        got = [g_ for g_ in got if g_]
        if got: sj[str(v_)] = got
    pk['서재(로컬 주석) 발췌 — 인용은 seojae.py 로 전문을 읽고, 장부 자료는 "서재"'] = sj
    trf = f'{N}/nt/tr/ntt{b}{c:03d}.jsonl'
    if os.path.exists(trf): pk['옮긴 까닭'] = {str(r['v']): {k: r.get(k) for k in ('lit', '까닭', '알릴 것', 'krvdiff') if r.get(k)} for r in map(json.loads, filter(str.strip, open(trf))) if r.get('v') in rng}
    if n == parts[0][0]: pk['장 머리(이 묶음이 맡음)'] = rp['chapters'][0]['장 머리']; pk['다음 장 앞부분'] = mz[c]['v'][:14] if c < len(mz) else []
    # 12-26 밤(사용자: "신약 쓸 때 다시 구약을 읽어 보고 쓰지 않게 … 바로바로 연결"): 구약↔신약 고리 색인(bridge.py)
    try:
        import bridge as _br
        if b >= 40: pk['구약 고리 — 이 절이 쓰거나 닿는 구약 구절(우리 본문 글자)과 거기 달린 구약 카드. 구약을 다시 찾아 읽지 말고 이것으로 써요. 카드는 검증 마침만 잇고, 아닌 것은 읽을거리'] = _br.for_part(b, c, range(x, y + 1))
        else:
            _ot = json.load(open(f'{N}/nt/bridge/_ot.json')); pk['신약이 이 절을 쓰는 곳(표 수 또는 card=이미 어느 카드가 듦) — 큰 카드가 그리스도께 이을 때는 여기 있는 장:절을 글에 적어요. 그래야 신약을 쓸 때 이 카드가 바로 불려 와요'] = {str(v): sorted(_ot[f'{b}:{c}:{v}'], key=lambda r: -(r[1] if isinstance(r[1], int) else 99))[:6] for v in range(x, y + 1) if f'{b}:{c}:{v}' in _ot}
    except Exception as _e: print('고리 색인 없음', _e)
    os.makedirs(f'{N}/nt/one', exist_ok=True); json.dump(pk, open(f'{N}/nt/one/{fid}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(fid, '절', len(vs), '글자', os.path.getsize(f'{N}/nt/one/{fid}.json'), 'IVP', len(pk['IVP 대목']), '되풀이', len(pk['되풀이 원어(주인이 카드를 씀)']), '눈에 띄는', len(lu), '이 장 카드', list(k2['이 장 카드 전문']))
