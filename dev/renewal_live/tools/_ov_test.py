# 12-19 작업 환경 복구 뒤의 빌드: 처음부터 다시 짓는 mkapp 대신, 57n 배포본 위에 그 뒤의 작업을 덧입힌다.
# (12-19 서버 교체로 2·3차 번역 검토 원본 등 mkapp 입력 일부가 사라져 처음부터 다시 지을 수 없음)
#
# 바탕(고정):  base57n/bible/   = 57n 배포본(mz, x, krv, he, smt …)
#             notes7/ff/nt_pre/ = 57n 빌드의 formfix 단계 직후 카드(문법 풀이·문단 나눔 전)
# 덧입힘(매번 처음부터 다시 적용, 그래서 몇 번 돌려도 결과가 같음):
#   1. notes7/cardfix2/*.jsonl   {id, old, new}            카드 속 문장 고침
#   2. notes7/formfix/ffNNN.jsonl (done 이면서 baked 아닌 묶음) {id, old, new}  원어 해설 여섯 단계 다시 쓰기
#   3. notes7/quotesync.json     [옛, 새]                   카드 속 옛 본문 인용 맞춤
#   4. formgloss(문법 이름 괄호 풀이, 다시 쓴 카드는 건너뜀)
#   5. notes7/subfix2.jsonl      {b,c,v,old,new}            본문 표기만 고침(절 풀이 없음)
#   6. rev4/out2/*.jsonl         {b,c,v,old,new,he,rd,gl,krv,why}  원어 근거 본문 고침 + 절 풀이(개역과 다른 곳) 추가
#   7. forms(원어 형태 fm), para(문단 나눔)
# 사용: python3 tools/overlay.py [--check]   (--check: 덧입힐 것 없이 돌려 배포본과 같은지 확인)
import json, os, glob, shutil, sys, re, importlib.util
R = '/home/claude/renewal'; BASE = f'{R}/base57n/bible'; NTPRE = f'{R}/notes7/ff/nt_pre'
APP = os.environ.get('OVERLAY_OUT', f'{R}/app'); OUTB = f'{APP}/bible'
CHECK = '--check' in sys.argv

def mod(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def rows(pattern):
    out = []
    for f in sorted(glob.glob(pattern)):
        for l in open(f):
            if l.strip(): out.append(json.loads(l))
    return out

log = {}
# 0. 바탕 깔기
shutil.rmtree(OUTB, ignore_errors=True)
shutil.copytree(BASE, OUTB)
shutil.rmtree(f'{OUTB}/nt'); shutil.copytree(NTPRE, f'{OUTB}/nt')

def each_nt(fn):
    for f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
        d = json.load(open(f)); ch = fn(d)
        if ch: json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))

_ALLCF = []   # 12-27: 통째로 다시 쓴 사전 카드(dict/out)에 덮이는 cfix 를 그 뒤에 다시 붙이려고 모아 둔다
_LATECF = []   # 12-27: 이름 바꿈(엘리콧 주석 등) 뒤의 글자로 쓴 늦은 cfix 는 그 단계 뒤에 한 번 더 붙인다
def str_replace_in(obj, old, new):
    """카드 안 모든 문자열에서 old 를 new 로(첫 번째 맞는 문자열 하나)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and old in v: obj[k] = v.replace(old, new, 1); return True
            if isinstance(v, (dict, list)) and str_replace_in(v, old, new): return True
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, str) and old in v: obj[i] = v.replace(old, new, 1); return True
            if isinstance(v, (dict, list)) and str_replace_in(v, old, new): return True
    return False

if not CHECK:
    # 1. cardfix2
    DONE_ALL = json.load(open(f'{R}/notes7/ff/done_test.json'))
    NTDONE = [b for b in DONE_ALL if b.startswith('nt')]   # 12-19 신약 장별 마무리 묶음
    def ntrows(kind): return [r for b in NTDONE if not (kind == 'cfix' and b.startswith(('ntk', 'ntw', 'ntf', 'ntv', 'ntx', 'nti', 'ntl'))) for r in rows(f'{R}/notes7/nt/{kind}/{b}.jsonl')]   # ntk 보강 cfix 는 맨 뒤(5-2)에
    CF = rows(f'{R}/notes7/cardfix2/*.jsonl') + ntrows('cfix'); hit = set()
    def _cf(d):
        ch = False
        for i, r in enumerate(CF):
            c = d.get(r['id'])
            if isinstance(c, dict) and str_replace_in(c, r['old'], r['new']): hit.add(i); ch = True
        return ch
    each_nt(_cf)
    log['카드 문장 고침(cardfix2)'] = f'{len(hit)}/{len(CF)}'
    if len(hit) < len(CF): log['cardfix2 못 찾음'] = [CF[i]['id'] for i in range(len(CF)) if i not in hit][:10]

    # 2. formfix (done − baked)
    done = set(json.load(open(f'{R}/notes7/ff/done_test.json')))
    baked = set(json.load(open(f'{R}/notes7/ff/baked.json')))
    FF = [r for b in sorted(done - baked) for r in rows(f'{R}/notes7/formfix/{b}.jsonl')]
    ok = set(); seen_card = set()
    def _ff(d):
        ch = False
        for i, r in enumerate(FF):
            c = d.get(r['id'])
            if not isinstance(c, dict): continue
            got = False
            if r.get('old') == '__s__': c['s'] = r['new']; got = True
            for bl in c.get('bl') or []:
                for it in bl.get('it') or []:
                    ps = it.get('p') or []
                    for k, x in enumerate(ps):
                        if isinstance(x, str) and (x == r['old'] or x[:60] == r['old'][:60]): ps[k] = r['new']; got = True
            if got:
                ok.add(i); c['_ff'] = 1; ch = True
                for bl in c.get('bl') or []:
                    for it in bl.get('it') or []:
                        if isinstance(it.get('p'), list): it['p'] = [x for x in it['p'] if x != '']
        return ch
    each_nt(_ff)
    log['원어 해설 다시 씀(formfix)'] = f'{len(ok)}/{len(FF)} 줄, 묶음 {sorted(done - baked)}'
    miss = [FF[i]['id'] for i in range(len(FF)) if i not in ok]
    if miss: log['formfix 못 찾음'] = miss[:10]

# 3. quotesync (바탕 nt_pre 에 이미 들어간 것도 있으나 옛→새 치환이라 다시 해도 같음)
QS = json.load(open(f'{R}/notes7/quotesync.json'))
n_qs = 0
for f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
    raw = open(f).read(); new = raw
    for a, b_ in QS: new = new.replace(a, b_)
    if new != raw: n_qs += sum(raw.count(a) for a, _ in QS); open(f, 'w').write(new)
log['옛 인용 맞춤(quotesync)'] = n_qs

# 4. formgloss
FG = mod('formgloss', f'{R}/notes7/formgloss.py'); log['문법 이름 풀이'] = FG.run(APP)

# 5·6. 본문 고침
changed_verses = []
if not CHECK:
    MZ = {}
    def mz(b):
        if b not in MZ: MZ[b] = json.load(open(f'{OUTB}/mz/{b:02d}.json'))
        return MZ[b]
    XX = {}
    def xx(b):
        if b not in XX: XX[b] = json.load(open(f'{OUTB}/x/{b:02d}.json'))
        return XX[b]
    bad = []; LNMAP = []
    NTDONE = [b for b in json.load(open(f'{R}/notes7/ff/done_test.json')) if b.startswith('nt')]
    def ntrows(kind): return [r for b in NTDONE for r in rows(f'{R}/notes7/nt/{kind}/{b}.jsonl')]
    for r in rows(f'{R}/notes7/subfix2.jsonl') + [r for b in NTDONE if not b.startswith(('ntk', 'ntw', 'ntf', 'ntv', 'ntx', 'nti', 'ntl')) for r in rows(f'{R}/notes7/nt/sub/{b}.jsonl')]:
        vs = mz(r['b'])[r['c'] - 1]['v']; t = vs[r['v'] - 1]
        if t.count(r['old']) != 1: bad.append(('subfix2', r['b'], r['c'], r['v'], r['old'])); continue
        vs[r['v'] - 1] = t.replace(r['old'], r['new']); changed_verses.append((r['b'], r['c'], r['v'], r['old'], r['new']))
        LNMAP.append((r['b'], r['c'], r['v'], r['old'], r['new'], r.get('ln') or {}, 'sub'))
    n4 = 0
    for r in rows(f'{R}/rev4/out2/*.jsonl') + ntrows('rev'):
        vs = mz(r['b'])[r['c'] - 1]['v']; t = vs[r['v'] - 1]
        if t.count(r['old']) != 1: bad.append(('rev4', r['b'], r['c'], r['v'], r['old'])); continue
        vs[r['v'] - 1] = t.replace(r['old'], r['new']); n4 += 1
        LNMAP.append((r['b'], r['c'], r['v'], r['old'], r['new'], r.get('ln') or {}, 'rev'))
        changed_verses.append((r['b'], r['c'], r['v'], r['old'], r['new']))
        xc = xx(r['b']).setdefault(str(r['c']), {}); vn = xc.setdefault('vn', {}).setdefault(str(r['v']), [])
        vn[:] = [m for m in vn if not (m.get('fx') and m.get('now') == r['old'])]   # 같은 자리의 옛 풀이는 새 것으로
        vn.append({'he': r['he'], 'rd': r['rd'], 'm': '원어 수정', 'fx': 1, 'krv': r['krv'], 'gl': r['gl'], 'was': r['old'], 'now': r['new'], 't': r['why'], 'alt': [], 'pick': ''})
    # 장 밖 통일(총괄): notes7/nt/post/*.jsonl — 모든 고침 뒤 표기만 바꿈 {b,c,v,old,new,why,ln?}
    npost = 0
    for r in ntrows('post') + [r for b in NTDONE if b.startswith(('ntk', 'ntw', 'ntf', 'ntv', 'ntx', 'nti', 'ntl')) for r in rows(f'{R}/notes7/nt/sub/{b}.jsonl')]:   # ntk 괄호 풀이도 여기(원어 고침 뒤)
        vs = mz(r['b'])[r['c'] - 1]['v']; t = vs[r['v'] - 1]
        if t.count(r['old']) != 1: bad.append(('post', r['b'], r['c'], r['v'], r['old'])); continue
        vs[r['v'] - 1] = t.replace(r['old'], r['new']); npost += 1
        LNMAP.append((r['b'], r['c'], r['v'], r['old'], r['new'], r.get('ln') or {}, 'sub'))
    log['장 밖 통일(post)'] = npost
    # 12-26 장을 처음부터 새로 옮긴 것(nt/tr/ntt*): 절 글·절 풀이를 통째로 바꾸고, 밑줄 낱말은 ln 지도대로(이을 말이 없으면 뗌). 쓰기(ntw)의 sub·rev 는 새 본문을 보고 쓴 것이라 이 뒤에 한 번 더 시도한다
    TRCH = set(); ntr = 0
    for r in ntrows('tr'):
        if 'h' in r and 'v' not in r: mz(r['b'])[r['c'] - 1]['h'] = r['h']; continue   # 소제목
        b, c, v = r['b'], r['c'], r['v']; mz(b)[c - 1]['v'][v - 1] = r['new']; xc = xx(b).setdefault(str(c), {}); TRCH.add((b, c)); ntr += 1
        xc.setdefault('vn', {}).pop(str(v), None)
        if r.get('vn'): xc['vn'][str(v)] = [dict(z, fx=1) if z.get('m') == '개역과 달라진 곳' else dict(z, ix=1) if z.get('m') == '원어 해석' else dict(z) for z in r['vn']]
        lv = xc.setdefault('ln', {}).get(str(v)) or []
        for e in lv:
            if e[1] not in r['new']: e[1] = (r.get('ln') or {}).get(e[1]) or ''
        if lv: lv[:] = [e for e in lv if e[1]]
        xc.setdefault('sp', {}).pop(str(v), None)
        if r.get('sp'): xc['sp'][str(v)] = r['sp']
    if TRCH:
        still = []
        for x_ in bad:   # 새 본문 기준으로 쓴 고침
            if x_[0] in ('rev4', 'post') and (x_[1], x_[2]) in TRCH:
                kind_ = 'rev' if x_[0] == 'rev4' else 'sub'; r = next((q for q in ntrows(kind_) if (q['b'], q['c'], q['v'], q['old']) == tuple(x_[1:5])), None); t = mz(x_[1])[x_[2] - 1]['v'][x_[3] - 1]
                if r and t.count(r['old']) == 1:
                    mz(x_[1])[x_[2] - 1]['v'][x_[3] - 1] = t.replace(r['old'], r['new']); LNMAP.append((r['b'], r['c'], r['v'], r['old'], r['new'], r.get('ln') or {}, kind_))
                    if kind_ == 'rev': xx(r['b'])[str(r['c'])].setdefault('vn', {}).setdefault(str(r['v']), []).append({'he': r['he'], 'rd': r['rd'], 'm': '개역과 달라진 곳', 'fx': 1, 'krv': r['krv'], 'gl': r['gl'], 'now': r['new'], 't': r['why'], 'alt': [], 'pick': ''})
                    continue
            still.append(x_)
        bad[:] = still
    log['새로 옮긴 절(tr)'] = ntr
    # 바뀐 절의 밑줄 낱말 맞춤: 줄에 적은 ln 지도 → 없으면 old→new 치환
    nln = nvn = ndrop = 0
    P = lambda z: z.rstrip('.?!,')
    for b, c, v, old, new, mp, kind in LNMAP:
        t = mz(b)[c - 1]['v'][v - 1]; xc = xx(b).get(str(c), {})
        for e in xc.get('ln', {}).get(str(v), []):
            if len(e) > 1 and e[1] and e[1] not in t:
                for cand in (mp.get(e[1]), e[1].replace(old, new), e[1].replace(P(old), P(new))):
                    if cand and cand in t: e[1] = cand; nln += 1; break
        vl = xc.get('vn', {}).get(str(v))
        if vl:
            keep = []
            for m in vl:
                nw = m.get('now')
                if nw and nw not in t and not (m.get('fx') and m.get('was') == old):
                    cand = nw.replace(P(old), P(new))
                    if cand in t: m['now'] = cand; nvn += 1
                    elif kind == 'rev' and (nw in old or P(old) in nw or old in nw): ndrop += 1; continue
                keep.append(m)
            vl[:] = keep
    log['밑줄 낱말 맞춤'] = nln; log['옛 절 풀이 맞춤·대체'] = f'{nvn} · {ndrop}'
    # 옛 절 풀이 직접 손보기: notes7/vnfix2.jsonl {b,c,v,now, set:{…}} 또는 {…, drop:1}
    nvf = 0
    for r in rows(f'{R}/notes7/vnfix2.jsonl'):
        vl = xx(r['b']).get(str(r['c']), {}).get('vn', {}).get(str(r['v']), [])
        for m in list(vl):
            if m.get('now') == r['now']:
                if r.get('drop'): vl.remove(m)
                else: m.update(r.get('set') or {})
                nvf += 1
    log['옛 절 풀이 손봄(vnfix2)'] = nvf
    # 낱말만 같아 잘못 걸린 카드 떼기: notes7/unlink2.jsonl {b,c,v,id}
    nul = 0
    for r in rows(f'{R}/notes7/unlink2.jsonl') + ntrows('unlink'):
        lv = xx(r['b']).get(str(r['c']), {}).get('ln', {}).get(str(r['v']))
        if lv:
            k = len(lv); lv[:] = [e for e in lv if e[0] != r['id']]; nul += k - len(lv)
    log['잘못 걸린 카드 뗌(unlink2)'] = nul
    # 12-19 밤 '층 전부' 리뉴얼: 절 풀이 다시 쓰기(nt/vn), 장 머리(nt/head), 대화 표시(nt/sp)
    nv = nvd = 0; vmiss = []
    def fuzzy(sub, t):   # 괄호 풀이 '(…)' 가 끼어든 본문에서 sub 찾기
        if not sub or sub in t: return sub
        pat = ''.join(re.escape(ch) + r'(?:\([^()]*\))?' for ch in sub)
        m = re.search(pat, t); return m.group(0) if m else None
    for r in ntrows('vn'):
        if r.get('add'):   # 12-27: 풀이가 없던 절에 새 절 풀이 {b,c,v,add:{he,rd,m,now,t…}}
            _l = xx(r['b']).setdefault(str(r['c']), {}).setdefault('vn', {}).setdefault(str(r['v']), [])
            if not any(m.get('now') == r['add'].get('now') for m in _l): _l.append(dict({'fx': 0, 'mk': 0, 'krv': '', 'gl': '', 'was': '', 'alt': [], 'pick': ''}, **r['add'])); nv += 1
            continue
        vl = xx(r['b']).get(str(r['c']), {}).get('vn', {}).get(str(r['v']))
        if not vl: vmiss.append((r['b'], r['c'], r['v'])); continue
        hit = None
        if r.get('now') is not None:
            hit = next((m for m in vl if m.get('now') == r['now']), None)
            if hit is None:
                t_ = mz(r['b'])[r['c'] - 1]['v'][r['v'] - 1]; f_ = fuzzy(r['now'], t_)
                hit = next((m for m in vl if f_ and (m.get('now') == f_ or fuzzy(m.get('now'), t_) == f_)), None)
                if hit is not None and f_ and not (r.get('set') or {}).get('now'): r = dict(r, set=dict(r.get('set') or {}, now=f_))
        elif r.get('번호') is not None and r['번호'] < len(vl):
            hit = vl[r['번호']]
        if hit is None: vmiss.append((r['b'], r['c'], r['v'], (r.get('now') or '')[:15])); continue
        if r.get('drop'): vl.remove(hit); nvd += 1; continue
        hit.update(r.get('set') or {}); nv += 1
    log['절 풀이 다시 씀·뺌(nt/vn)'] = f'{nv} · {nvd}'
    if vmiss: log['절 풀이 못 찾음'] = vmiss
    nfz = 0
    for b in list(XX):
        if b < 40: continue
        for cs, xc in XX[b].items():
            if not isinstance(xc, dict): continue
            for vs_, ns in (xc.get('vn') or {}).items():
                try: t = mz(b)[int(cs) - 1]['v'][int(vs_) - 1]
                except Exception: continue
                for n in ns:
                    f = fuzzy(n.get('now'), t)
                    if f and f != n.get('now'): n['now'] = f; nfz += 1
            for vs_, ls in (xc.get('ln') or {}).items():
                try: t = mz(b)[int(cs) - 1]['v'][int(vs_) - 1]
                except Exception: continue
                for e in ls:
                    if len(e) > 1 and e[1]:
                        f = fuzzy(e[1], t)
                        if f and f != e[1]: e[1] = f; nfz += 1
    log['괄호 풀이에 맞춘 절 풀이·밑줄'] = nfz
    nh = 0
    for r in ntrows('head'):
        xc = xx(r['b']).setdefault(str(r['c']), {}); xc.update(r.get('set') or {}); nh += 1
    nsp = 0
    for r in ntrows('sp'):
        xc = xx(r['b']).setdefault(str(r['c']), {}); xc.setdefault('sp', {})[str(r['v'])] = r['sp']; nsp += 1
    log['장 머리·대화 표시'] = f'{nh} · {nsp}'
    for b, d in MZ.items(): json.dump(d, open(f'{OUTB}/mz/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    if TRCH:   # 새로 옮긴 장은 줄이 달라지니 대화 꼴(dg)을 그 장만 다시 계산
        import tempfile; td = tempfile.mkdtemp(); dlg = mod('dialog', f'{R}/tools/dialog.py')
        for d_ in ('x', 'mz'): os.makedirs(f'{td}/{d_}')
        for b in sorted({b for b, _ in TRCH}): json.dump(XX[b], open(f'{td}/x/{b:02d}.json', 'w'), ensure_ascii=False); json.dump(MZ[b], open(f'{td}/mz/{b:02d}.json', 'w'), ensure_ascii=False)
        keep_ = open(f'{R}/notes5/sp_fixlog_rest.json').read() if os.path.exists(f'{R}/notes5/sp_fixlog_rest.json') else None
        dlg.run(td)
        if keep_ is not None: open(f'{R}/notes5/sp_fixlog_rest.json', 'w').write(keep_)
        for b, c in TRCH:
            nd = json.load(open(f'{td}/x/{b:02d}.json')).get(str(c), {})
            for k_ in ('dg', 'dq', 'dgh', 'sp'):
                if k_ in nd: XX[b][str(c)][k_] = nd[k_]
                else: XX[b][str(c)].pop(k_, None)
        shutil.rmtree(td)
    for b, d in XX.items(): json.dump(d, open(f'{OUTB}/x/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    log['본문 고침'] = f'표기 {len(rows(f"{R}/notes7/subfix2.jsonl")) + len(ntrows("sub"))} · 원어 {n4}'
    # 5-1. 새 카드·연결 (신약 장별 마무리) — 본문 고침 뒤라 term 은 고친 본문 기준
    NTJ = {}
    def ntj(b):
        if b not in NTJ: NTJ[b] = json.load(open(f'{OUTB}/nt/{b:02d}.json'))
        return NTJ[b]
    # 2027-01-02: dict/out 으로 낸 **새** 카드(옛 책에 없던 id)는 연결을 붙이기 전에 그 책 파일에 넣어 둔다(묶음이 done 목록에 있을 때만)
    nnewd = 0
    for _b in NTDONE:
        for _r in rows(f'{R}/notes7/nt/dict/out_{_b}.jsonl') if os.path.exists(f'{R}/notes7/nt/dict/out_{_b}.jsonl') else []:
            _m = re.match(r'^[a-z]+-(\d\d)-\d', _r['id'])
            if _m and not any(_r['id'] in json.load(open(f)) for f in ([f'{OUTB}/nt/{_m.group(1)}.json'] if os.path.exists(f'{OUTB}/nt/{_m.group(1)}.json') else [])):
                ntj(int(_m.group(1)))[_r['id']] = json.loads(json.dumps(_r['card'])); nnewd += 1
    if nnewd: log['dict/out 새 카드 넣음'] = nnewd
    def findcard(cid):   # 카드 id 의 책 파일(원본)을 먼저 — 다른 책 파일에는 사본이 있다(12-20 마감 정리에서 발견)
        m_ = re.match(r'^n[tn]-(\d\d)-', cid or '')
        if m_ and os.path.exists(f'{OUTB}/nt/{m_.group(1)}.json') and cid in ntj(int(m_.group(1))): return ntj(int(m_.group(1)))[cid]
        for f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
            bb = int(os.path.basename(f)[:2]); d = ntj(bb)
            if cid in d: return d[cid]
        return None
    seq = {}; nnew = nlink = 0; badn = []; NEWMAP = {}
    for r in sorted(ntrows('new'), key=lambda r: 1 if r.get('link') else 0):   # 새 카드 먼저, 연결은 뒤(새 카드로 잇는 'new:절:낱말' 연결을 위해)
        b, c, v = r['b'], r['c'], r['v']; t = mz(b)[c - 1]['v'][v - 1]
        if str(r.get('link', '')).startswith('new:'):
            _, nv, nterm = r['link'].split(':', 2); nid = NEWMAP.get((b, c, int(nv), nterm))
            if not nid: badn.append((b, c, v, 'link ' + r['link'])); continue
            r = dict(r, link=nid)
        if r['term'] not in t:   # 뒤 단계(post 등)가 바꾼 글이면 같은 치환을 낱말에도
            for bb, cc, vv, old, new, mp, kind in LNMAP:
                if (bb, cc, vv) == (b, c, v):
                    for cand in (mp.get(r['term']), r['term'].replace(old, new), r['term'].replace(old.rstrip('.?!,'), new.rstrip('.?!,'))):
                        if cand and cand in t: r = dict(r, term=cand); break
        if r['term'] not in t and fuzzy(r['term'], t): r = dict(r, term=fuzzy(r['term'], t))
        if r['term'] not in t: badn.append((b, c, v, r['term'])); continue
        try: _LDONE
        except NameError: _LDONE = set()
        lnv = xx(b).setdefault(str(c), {}).setdefault('ln', {}).setdefault(str(v), [])
        if r.get('link'):
            cd = findcard(r['link'])
            if cd is None: badn.append((b, c, v, 'link ' + r['link'])); continue
            ntj(b).setdefault(r['link'], cd)
            ex = next((e for e in lnv if e[0] == r['link'] and e[1] == r['term']), None)   # 12-26: 같은 카드라도 밑줄 말이 다르면 따로 붙인다(전에는 카드 제자리 밑줄에 남의 연결 설명이 덮였음)
            if ex is None and r['link'] not in {i for (b_, c_, v_, _t), i in NEWMAP.items() if (b_, c_, v_) == (b, c, v)}: ex = next((e for e in lnv if e[0] == r['link'] and (b in (40, 41) or (id(e) not in _LDONE and (e[1] in r['term'] or r['term'] in e[1] or e[1] not in t)))), None)   # 12-29: 옛 밑줄과 말이 전혀 다르면 덮지 않고 새 밑줄을 만든다(레 7:24 ‘먹는 건 절대 안 된다’에 ‘써도 된다’ 설명이 붙었음). 이 절이 제자리인 새 카드일 때만 따로 붙임. 12-27: 이번 빌드에서 이미 다른 밑줄로 붙인 줄에는 덮지 않는다(9:7 두 밑줄이 한 카드로 갈 때 설명이 뒤섞였음). 마태·마가는 그 뒤 whyfix 가 합쳐진 꼴을 기준으로 고쳤으니 그대로
            if ex is not None:   # 이미 붙은 카드면 연결 설명만 바꾼다(중복 붙이기 금지)
                while len(ex) < 4: ex.append(cd.get('k', 'hebrew') if len(ex) == 2 else '')
                ex[3] = r.get('why', ''); _LDONE.add(id(ex)); nlink += 1; continue
            lnv.append([r['link'], r['term'], cd.get('k', 'hebrew'), r.get('why', '')]); _LDONE.add(id(lnv[-1])); nlink += 1
        elif r.get('id'):   # 12-26: 이 장 옛 카드를 통째로 새로 씀(id 는 그대로 두어 다른 책의 연결이 살아 있게). 사본이 여러 책 파일에 있으면 모두 바꾼다
            nf = 0
            for f_ in sorted(glob.glob(f'{OUTB}/nt/*.json')):
                d_ = ntj(int(os.path.basename(f_)[:2]))
                if r['id'] in d_:
                    old_ = d_[r['id']]; cd = json.loads(json.dumps(r['card'])); cd.setdefault('b', old_.get('b', '')); cd.setdefault('l', old_.get('l', '')); d_[r['id']] = cd; nf += 1
            if not nf: badn.append((b, c, v, 'full ' + r['id'])); continue
            ex = next((e for e in lnv if e[0] == r['id']), None)
            if ex is None: lnv.append([r['id'], r['term'], r['card'].get('k', 'hebrew')])
            else:
                ex[1] = r['term']
                if len(ex) > 2: ex[2] = r['card'].get('k', 'hebrew')
                del ex[3:]
            NEWMAP[(b, c, v, r['term'])] = r['id']; nnew += 1
        else:
            key = (b, c, v); seq[key] = seq.get(key, 0) + 1
            cid = f'nn-{b:02d}-{c:03d}-{v:03d}{chr(96 + seq[key])}'
            cd = dict(r['card']); cd.setdefault('b', ''); cd.setdefault('l', f"{json.load(open(f'{R}/book_names.json'))[b - 1]} {c}:{v}");
            ntj(b)[cid] = cd; lnv.append([cid, r['term'], cd.get('k', 'hebrew')]); nnew += 1
            NEWMAP[(b, c, v, r['term'])] = cid
    # 5-2. 신약 보강(ntk*): 늦은 문장 고침(cfix) · 문단 보태기(add) · 켈러 지점(kp) · 소제목 순서 (12-19 밤)
    KDONE = [b for b in NTDONE if b.startswith(('ntk', 'ntw', 'ntf', 'ntv', 'ntx', 'nti', 'ntl'))]
    def krows(kind, KD=None): return [dict(r, _b=b) for b in (KD if KD is not None else KDONE) for r in rows(f'{R}/notes7/nt/{kind}/{b}.jsonl')]
    ORDER = ['시제·문법이 보여 주는 의미', '실제 용례와 당시 배경', '성경 전체에서 이어지는 흐름', '그리스도에게 이어지는 길', '이어지는 물음', '다른 해석과 판단 근거', '설교자·주석가의 관점']
    def kid(r):
        cid = r.get('card') or r.get('id') or ''
        if cid.startswith('new:'): cid = NEWMAP.get((r['b'], r['c'], r['v'], cid[4:]), '')
        return cid
    GK0 = mod('grko', f'{R}/notes7/grko.py')   # 작업자는 읽기 붙은 배포본을 보고 old 를 적었으니, 문장 고침 전에 같은 읽기를 먼저 붙인다
    for bb in range(40, 67):
        if not os.path.exists(f'{OUTB}/nt/{bb:02d}.json'): continue
        for cd in ntj(bb).values():
            for sec in cd.get('bl') or []:
                for it in sec.get('it') or []:
                    ps = it.get('p') or []
                    for i_, p_ in enumerate(ps):
                        if isinstance(p_, str): ps[i_] = GK0.fix_para(p_)[0]
    kbad = []; nkc = nka = nkp = 0
    _LATECF.clear(); _ALLCF.clear()
    MT = lambda b: b.startswith(('ntv40', 'ntx40'))   # 12-20: 마가부터 쓰기(ntw)는 마태 마감·검증 뒤 배포본을 보고 썼다 → 그 뒤에, 그 권 검증(ntv41…)은 다시 그 뒤에
    for KD in ([b for b in KDONE if b.startswith('ntk')], [b for b in KDONE if b.startswith('ntf40')], [b for b in KDONE if MT(b)], [b for b in KDONE if b.startswith('ntw')], [b for b in KDONE if (b.startswith(('ntv', 'ntx')) or (b.startswith('ntf') and not b.startswith('ntf40'))) and not MT(b)], [b for b in KDONE if b.startswith(('nti', 'ntl'))]):   # 12-22: IVP 보강(nti)·근거 장부(ntl)는 배포본(총괄 zz 뒤)을 보고 쓰므로 맨 뒤 무리   # 12-20: 마가부터 마감 정리(ntf41…)는 쓰기(ntw) 뒤, 검증 묶음과 같은 무리   # 보강 → 마감 정리 → 장별 검증 고침   # 보강 먼저, 마감 정리는 그 뒤
        def _cfix(r):
            if re.match(r'^n[tn]-\d\d-', r['id']):
                cd = findcard(r['id'])
                return cd is not None and str_replace_in(cd, r['old'], r['new'])
            ok_ = False   # 사전·인물 카드처럼 책 번호 없는 카드는 사본이 여러 책 파일에 있다 → 모두 고침
            for f_ in sorted(glob.glob(f'{OUTB}/nt/*.json')):
                d_ = ntj(int(os.path.basename(f_)[:2]))
                if r['id'] in d_ and str_replace_in(d_[r['id']], r['old'], r['new']): ok_ = True
            return ok_
        retry = []
        for r in krows('cfix', KD):
            _ALLCF.append(r)
            if not _cfix(r): retry.append(r); continue
            nkc += 1
        for r in krows('add', KD):
            cid = kid(r); cd = findcard(cid) if cid else None
            if cd is None: kbad.append(('add', r.get('id'))); continue
            if r.get('mode') == 'drop':   # 12-20: 소제목째 빼기(이름 바꿀 때 drop + append)
                for x in cd['bl']: x['it'] = [i for i in x.get('it') or [] if i.get('h') != r.get('h')]
                nka += 1; continue
            ps = [p for p in (r.get('p') or []) if (p or '').strip()]; h = r.get('h', '')
            if not ps: continue   # 빈 표시 줄
            if h == '본문 해설':
                sec = next((x for x in cd['bl'] if x['s'] == '본문 해설'), None)
                if sec is None: sec = {'s': '본문 해설', 'it': [{'p': []}]}; cd['bl'].insert(0, sec)
                it = sec['it'][0]
                if r.get('mode') != 'replace' and str(r.get('_b', '')).startswith('nti') and it.get('p') and str(it['p'][-1]).startswith('설교에서'):   # 12-22: 여섯 단계의 마지막(설교) 문단 뒤에 붙지 않게
                    it['p'] = it['p'][:-1] + ps + it['p'][-1:]; nka += 1; continue
                it['p'] = ps if r.get('mode') == 'replace' else it.get('p', []) + ps; nka += 1; continue
            deep = next((x for x in cd['bl'] if x['s'] == '더 깊이 읽기'), None)
            if deep is None: deep = {'s': '더 깊이 읽기', 'it': []}; cd['bl'].append(deep)
            it = next((x for x in deep['it'] if x.get('h') == h), None)
            if it is None: deep['it'].append({'h': h, 'p': ps})
            elif r.get('mode') == 'replace': it['p'] = ps
            else: it['p'] = it.get('p', []) + ps
            nka += 1
        for r in retry:   # 12-20: 같은 묶음 무리의 문단 바꿈(add) 뒤에 생긴 글을 고치는 줄은 add 뒤에 한 번 더
            if _cfix(r): nkc += 1
            else: kbad.append(('cfix', r['_b'], r['id'], r['old'][:30])); _LATECF.append(r)
        for r in krows('kp', KD):
            cid = kid(r)
            if not cid or findcard(cid) is None: kbad.append(('kp', r.get('card'))); continue
            kv = xx(r['b']).setdefault(str(r['c']), {}).setdefault('kp', {}).setdefault(str(r['v']), [])
            if cid not in kv: kv.append(cid); nkp += 1
            if r.get('why'): xx(r['b'])[str(r['c'])].setdefault('kw', {})[cid] = [r.get('t') or '', r['why']]   # 12-27 사용자: 왜 주목하는지 설명이 없다 → 관점과 까닭을 앱에 넘긴다
    nord = 0
    for bb in range(40, 67):
        if not os.path.exists(f'{OUTB}/nt/{bb:02d}.json'): continue
        for cd in ntj(bb).values():
            for sec in cd.get('bl') or []:
                if sec.get('s') != '더 깊이 읽기': continue
                its = sec.get('it') or []
                key = lambda x: ORDER.index(x.get('h')) if x.get('h') in ORDER else ORDER.index('설교자·주석가의 관점') - 0.5
                new = sorted(its, key=key)
                if new != its: sec['it'] = new; nord += 1
    log['보강(ntk) 문장 고침·문단 보탬·켈러 지점·소제목 정렬'] = f'{nkc} · {nka} · {nkp} · {nord}'
    nsync = 0   # 원본 카드를 고쳤으면 다른 책 파일의 사본도 같게
    for f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
        bb = int(os.path.basename(f)[:2]); d = ntj(bb)
        for cid in list(d):
            m_ = re.match(r'^n[tn]-(\d\d)-', cid)
            if not m_ or int(m_.group(1)) == bb: continue
            ob = int(m_.group(1))
            if not os.path.exists(f'{OUTB}/nt/{ob:02d}.json'): continue
            o = ntj(ob).get(cid)
            if o is not None and o is not d[cid] and o != d[cid]: d[cid] = o; nsync += 1
    log['다른 책 파일의 카드 사본 맞춤'] = nsync
    if kbad: log['보강 못 붙임'] = kbad
    # 5-9. 밑줄 답 고치기(whyfix, 12-24): 다른 절 카드로 떠넘기던 연결 설명을 그 말의 답으로. old 가 다르면 건드리지 않고 알린다
    _wfbad = []; _wfn = 0
    for r in rows(f'{R}/notes7/nt/whyfix/_apply.jsonl'):
        lnv = (XX.get(r['b']) or {}).get(str(r['c']), {}).get('ln', {}).get(str(r['v']), [])
        ex = next((e for e in lnv if e[0] == r['id'] and e[1] == r['term'] and (e[3] if len(e) > 3 else '') == r['old']), None)
        if ex is None: _wfbad.append((r['b'], r['c'], r['v'], r['term'])); continue
        if r['verdict'] == '뗌': lnv.remove(ex); _wfn += 1; continue
        while len(ex) < 4: ex.append('hebrew' if len(ex) == 2 else '')
        ex[3] = r['why']; ex[1] = r.get('new_term') or ex[1]; _wfn += 1
    print('밑줄 답 고침', _wfn, '못 붙임', len(_wfbad), _wfbad[:8])
    for b, d in MZ.items(): json.dump(d, open(f'{OUTB}/mz/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    for b, d in XX.items(): json.dump(d, open(f'{OUTB}/x/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    for b, d in NTJ.items(): json.dump(d, open(f'{OUTB}/nt/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    # 빈 문단 지우기(cfix 로 비운 문단 등) + 카드 출처 칸 손보기(nt/src: {id, src:[[글, 주소]…]} 통째로 바꿈)
    SRC = {}; SRCB = {}
    for b_ in NTDONE:
        for r in rows(f'{R}/notes7/nt/src/{b_}.jsonl'):
            if not (r.get('id') and isinstance(r.get('src'), list)): continue
            m_ = re.match(r'^nt[fvx](\d+)_(\d+)_(\d+)$', b_); mc = re.match(r'^n[tn]-(\d\d)-(\d\d\d?)', r['id'])
            fit = bool(m_ and mc and int(mc.group(1)) == int(m_.group(1)) and int(m_.group(2)) <= int(mc.group(2)) <= int(m_.group(3)))
            if b_.endswith(('_zz', '_s3')): fit = True   # 총괄 마무리 고침은 늘 이김
            if r['id'] in SRC and SRCB.get(r['id']) and not fit: continue   # 이미 맞는 묶음 것이 있으면 그대로
            SRC[r['id']] = r['src']; SRCB[r['id']] = fit
    SADD = {}
    SFINAL = {r['id'] for b in NTDONE if b.startswith(('ntf', 'ntv', 'ntx')) for r in rows(f'{R}/notes7/nt/src/{b}.jsonl')}
    LATE = [b for b in NTDONE if b.startswith(('nti', 'ntl'))]   # 12-22
    SADD2 = {}; SFIX = {}; sbad = []
    for b_ in LATE:
        for r in rows(f'{R}/notes7/nt/srcadd/{b_}.jsonl'):
            cid = r.get('id', '')
            if cid.startswith('new:'): cid = NEWMAP.get((r['b'], r['c'], r['v'], cid[4:]), cid)
            SADD2.setdefault(cid, []).extend([list(x) for x in r.get('add') or []])
        for r in rows(f'{R}/notes7/nt/srcfix/{b_}.jsonl'):
            if r.get('id') and r.get('old'): SFIX.setdefault(r['id'], []).append(r)
    for r in [r for b in NTDONE if b not in LATE for r in rows(f'{R}/notes7/nt/srcadd/{b}.jsonl')]:
        cid = r.get('id', '')
        if cid.startswith('new:'): cid = NEWMAP.get((r['b'], r['c'], r['v'], cid[4:]), cid)
        SADD.setdefault(cid, []).extend([list(x) for x in r.get('add') or []])
    nempty = nsrc = nmark = 0
    # 12-20: 고침 지시 글('(문장 삭제)', '(설교자 이름을 밝히거나, 문단 삭제)')이 독자 글로 새던 것 — 안전망으로 지움
    NAMEFIX = [('메이어', '마이어'), ('아봇스미스', '애벗스미스'), ('아보트스미스', '애벗스미스'), ('애보트스미스', '애벗스미스'), ('구약 카드와 이어 읽기', '구약과 이어 읽기')]   # 12-20 주석가 이름 통일
    MARK = re.compile(r'\s*\((?:문장|문단|설교자)[^()]{0,120}?(?:삭제|지움|뺌|밝히)[^()]{0,120}?\)|\s*\([^()]{0,60}또는 앱 안에서[^()]{0,80}\)')
    for f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
        d = json.load(open(f)); ch = False
        for k, cd in d.items():
            for bl in cd.get('bl') or []:
                for it in bl.get('it') or []:
                    if isinstance(it.get('p'), list):
                        np_ = [MARK.sub('', x) if isinstance(x, str) else x for x in it['p']]
                        if np_ != it['p']: nmark += sum(1 for a, b2 in zip(np_, it['p']) if a != b2); it['p'] = np_; ch = True
                    ps = it.get('p')
                    if isinstance(ps, list) and any(not (x or '').strip() for x in ps):
                        it['p'] = [x for x in ps if (x or '').strip()]; nempty += 1; ch = True
            # 12-20: 문단을 다 지워 빈 소제목만 남은 칸은 소제목째 지움
            for bl in cd.get('bl') or []:
                its = bl.get('it')
                if isinstance(its, list):
                    keep = [it for it in its if not (isinstance(it, dict) and 'p' in it and not [x for x in (it.get('p') or []) if (x or '').strip()] and not any(it.get(z) for z in ('t', 'w', 'tm', 'tbl', 'img')))]
                    if len(keep) != len(its): bl['it'] = keep; nempty += 1; ch = True
            if isinstance(cd.get('bl'), list):
                kb = [bl for bl in cd['bl'] if not (isinstance(bl, dict) and 'it' in bl and not bl['it'] and not bl.get('p'))]
                if len(kb) != len(cd['bl']): cd['bl'] = kb; nempty += 1; ch = True
            if k in SRC and cd.get('src') != SRC[k]: cd['src'] = [list(y) for y in SRC[k]]; nsrc += 1; ch = True   # 12-22: 책 파일마다 사본을 따로(줄 고침이 다른 사본에 번지지 않게)
            for x in SADD.get(k, []):   # 마감 정리(ntf)가 낸 출처는 완성본 — 보강 출처는 같은 항목이 이미 있으면 넣지 않음
                if k in SFINAL:
                    jt = ' '.join(str(y[0]) for y in cd.get('src') or []); key = re.search(r'「([^」]+)」', str(x[0]))
                    au_ = str(x[0]).split(',')[0].split('「')[0].strip()   # 2027-01-02: ‘토라 주석’처럼 여러 사람이 같은 책 이름을 쓰면 지은이까지 같아야 같은 항목
                    if (key and any(key.group(1) in str(y[0]) and au_ in str(y[0]) for y in cd.get('src') or [])) or str(x[0])[:12] in jt: continue
                if x not in (cd.get('src') or []): cd.setdefault('src', []).append(list(x)); nsrc += 1; ch = True
            for r in SFIX.get(k, []):   # 12-22: 출처 줄 한 줄 고침(old 가 든 줄 → new, new 가 빈 글이면 줄 삭제, url 이 있으면 주소도)
                hit = False
                for y in cd.get('src') or []:
                    if r['old'] in str(y[0]):
                        y[0] = str(y[0]).replace(r['old'], r.get('new', '')); hit = True
                        if r.get('url') is not None and len(y) > 1: y[1] = r['url']
                if hit: cd['src'] = [y for y in cd['src'] if str(y[0]).strip()]; nsrc += 1; ch = True
                else: sbad.append((k, r['old'][:30]))
            for x in SADD2.get(k, []):
                if not any(str(y[0]) == str(x[0]) for y in cd.get('src') or []): cd.setdefault('src', []).append(list(x)); nsrc += 1; ch = True
            s0 = json.dumps(cd, ensure_ascii=False); s1 = s0
            for a_, b_n in NAMEFIX: s1 = s1.replace(a_, b_n)
            if s1 != s0: d[k] = json.loads(s1); ch = True
        if ch: json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    if sbad: log['출처 줄 고침 못 붙임'] = sbad
    log['빈 문단 지움·출처 칸 바꿈·지시 글 지움'] = f'{nempty} · {nsrc} · {nmark}'
    # 연결 설명 앞에 깨진 틀 문장('이 해설은 에 달린 카드예요.')이 붙은 곳 — 전권(12-19 발견 247곳)
    nbrk = 0
    for f in sorted(glob.glob(f'{OUTB}/x/*.json')):
        d = json.load(open(f)); ch = False
        for cx in d.values():
            if not isinstance(cx, dict): continue
            for ls in (cx.get('ln') or {}).values():
                for e in ls:
                    if len(e) > 3 and isinstance(e[3], str) and e[3].startswith('이 해설은 다른 절에 달린 카드예요. 이 절과 이어지는 까닭:'):   # 2027-01-02 작업 말
                        e[3] = e[3].split('이어지는 까닭:', 1)[1].strip(); nbrk += 1; ch = True
                    if len(e) > 3 and isinstance(e[3], str) and e[3].startswith('이 해설은 에 달린 카드예요.'):
                        e[3] = e[3][len('이 해설은 에 달린 카드예요.'):].lstrip(); nbrk += 1; ch = True
        if ch: json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    log['깨진 연결 설명 틀 지움'] = nbrk
    log['새 카드·연결'] = f'{nnew} · {nlink}'
    # 2027-01-02: 민수기 총괄 묶음이 뗀 연결을 다른 묶음(new)이 다시 붙인 것 → 마지막에 한 번 더 뗀다(다른 책은 뗀 뒤 일부러 다시 단 것이 있어 건드리지 않음)
    for r in ntrows('unlink'):
        if r.get('b') != 4: continue
        _p = f'{OUTB}/x/{r["b"]:02d}.json'; _d = json.load(open(_p)); _l = ((_d.get(str(r['c'])) or {}).get('ln') or {}).get(str(r['v']))
        if _l and len(_l) > 1 and any(e[0] == r['id'] for e in _l):
            _l[:] = [e for e in _l if e[0] != r['id']]; json.dump(_d, open(_p, 'w'), ensure_ascii=False, separators=(',', ':'))
    if badn: log['새 카드 못 붙임'] = badn
    if bad: log['본문 고침 못 함(old 가 절에 정확히 한 번 있지 않음)'] = bad
    # 밑줄(ln)·옛 절 풀이가 바뀐 낱말에 걸려 있으면 알림
    warn = []
    for b, c, v, old, new in changed_verses:
        xc = json.load(open(f'{OUTB}/x/{b:02d}.json')).get(str(c), {})
        t = json.load(open(f'{OUTB}/mz/{b:02d}.json'))[c - 1]['v'][v - 1]
        for e in (xc.get('ln') or {}).get(str(v), []):
            if len(e) > 1 and e[1] and e[1] not in t: warn.append(f'{b}:{c}:{v} 밑줄 "{e[1]}" 이 본문에 없음')
        for m in (xc.get('vn') or {}).get(str(v), []):
            if m.get('now') and m['now'] not in t: warn.append(f'{b}:{c}:{v} 절 풀이 now "{m["now"][:20]}" 가 본문에 없음')
    if warn: log['살펴볼 것'] = warn

# 6-9. 사전 카드 통째로 다시 쓴 것(12-27, 사용자가 본 처음 읽는 사람 확인: 옛 인물·지명 카드에 작업 말·문법 말·옛 인용). notes7/nt/dict/out*.jsonl {id, card}
#      같은 id 의 사본이 여러 책 파일에 있으니 모두 바꾼다. 옛 카드의 b(갈래)·l(대표 절)은 살린다.
_DC = {}
for _f in sorted(glob.glob(f'{R}/notes7/nt/dict/out*.jsonl')):
    for _l in open(_f):
        if _l.strip(): _r = json.loads(_l); _DC[_r['id']] = _r['card']
_dn = 0
for _f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
    _d = json.load(open(_f)); _ch = False
    for _k in list(_d):
        if _k in _DC:
            _c = json.loads(json.dumps(_DC[_k]))
            for _x in ('b', 'l'):
                if _x in _d[_k]: _c.setdefault(_x, _d[_k][_x])
            _d[_k] = _c; _ch = True; _dn += 1
    if _ch: json.dump(_d, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
print('사전 카드 다시 씀 :', len(_DC), '장, 사본', _dn)
# 12-27: 통째로 다시 쓴 카드가 그 뒤에 쓴 손보기·확인 고침(cfix)을 덮는다(창 10장 확인에서 드러남) → 새 카드에 옛 글자가 있고 새 글자가 아직 없으면 다시 붙인다
_rc = 0
if _DC:
    _rows = [r for r in _ALLCF if r['id'] in _DC and r.get('old')]
    if _rows:
        for _f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
            _d = json.load(open(_f)); _ch = False
            for _r in _rows:
                if _r['id'] in _d:
                    _s = json.dumps(_d[_r['id']], ensure_ascii=False)
                    if json.dumps(_r['old'], ensure_ascii=False)[1:-1] in _s and not (_r.get('new') and _r['old'] in _r['new'] and json.dumps(_r['new'], ensure_ascii=False)[1:-1] in _s):   # 보태는 고침(old 가 new 안)만 '이미 붙음'을 new 로 가린다. 줄이는 고침(new 가 old 안)은 old 가 있으면 붙인다
                        if str_replace_in(_d[_r['id']], _r['old'], _r['new']): _ch = True; _rc += 1
            if _ch: json.dump(_d, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
log['다시 쓴 사전 카드에 cfix 다시 붙임'] = _rc
# 2027-01-02: 손보기(…c)·확인 단계가 낸 출처 더하기(srcadd)도 통째 카드에 덮이지 않게 다시 더한다
_sa = 0
if _DC:
    _add = {}
    for _b in NTDONE:
        if re.match(r'^nt[vx]\d{5}', _b) and not _b.endswith('a'):
            for _r in rows(f'{R}/notes7/nt/srcadd/{_b}.jsonl'):
                if _r.get('id') in _DC: _add.setdefault(_r['id'], []).extend(_r.get('add') or [])
    for _f in sorted(glob.glob(f'{OUTB}/nt/*.json')) if _add else []:
        _d = json.load(open(_f)); _ch = False
        for _k, _v in _add.items():
            if _k in _d:
                _s0 = _d[_k].setdefault('src', [])
                for _x in _v:
                    if not any(_y and _y[0] == _x[0] for _y in _s0): _s0.append(list(_x)); _ch = True; _sa += 1
        if _ch: json.dump(_d, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
log['통째 카드에 출처 더함'] = _sa
# 7. forms, para
FM = mod('forms', f'{R}/notes7/forms.py'); FM.run(OUTB)
# 12-26 밤: 엘리콧 주석의 복음서는 플럼프터가, 매튜 풀 주석의 복음서는 이어 쓴 사람이 썼다 → 사람 이름을 책 이름으로(출처 칸은 그대로)
def _who(o, n):
    if isinstance(o, str):
        t = re.sub(r'엘리콧(?! 주석| 엮음)(\((?:[A-Za-z .]+)\))?(?!\()', lambda m: '엘리콧 주석' + (m.group(1) or ''), o)
        t = re.sub(r'매튜 풀(?! 주석)(\((?:[A-Za-z .]+)\))?(?!\()', lambda m: '매튜 풀 주석' + (m.group(1) or ''), t)
        t = t.replace('이븐 에스라', '이븐 에즈라')   # 2027-01-02 이름 통일
        if t != o: n[0] += 1
        return t
    if isinstance(o, list): return [_who(x, n) for x in o]
    if isinstance(o, dict): return {k: (v if k == 'src' else _who(v, n)) for k, v in o.items()}
    return o
_n = [0]
for _f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
    _d = json.load(open(_f)); _d2 = {k: _who(v, _n) for k, v in _d.items()}
    if _d2 != _d: json.dump(_d2, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
for _f in sorted(glob.glob(f'{OUTB}/x/*.json')):
    _d = json.load(open(_f)); _d2 = _who(_d, _n)
    if _d2 != _d: json.dump(_d2, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
log['주석 이름을 책 이름으로(엘리콧·매튜 풀)'] = _n[0]
# 12-27: 앱에 보이는 글자(이름 바꿈 뒤)로 쓴 cfix 가 앞 단계에서 못 붙었으면 여기서 다시 붙인다
_lc = 0; _still = []
if _LATECF:
    _files = {f: json.load(open(f)) for f in sorted(glob.glob(f'{OUTB}/nt/*.json'))}; _dirty = set()
    for _r in _LATECF:
        _ok = False
        for _f, _d in _files.items():
            if _r['id'] not in _d: continue
            _s = json.dumps(_d[_r['id']], ensure_ascii=False); _hn = bool(_r.get('new')) and any(all(json.dumps(_p, ensure_ascii=False)[1:-1] in _s for _p in _nw.split('\n\n') if _p.strip()) for _nw in (_r['new'], _who(_r['new'], [0]))); _ho = json.dumps(_r['old'], ensure_ascii=False)[1:-1] in _s
            if _hn and (_r['old'] in _r['new'] or not _ho): _ok = True   # 이미 붙은 줄은 또 붙이지 않는다(보태는 고침이 두 번 찍히던 문제). 줄이는 고침은 old 가 남아 있으면 붙인다
            elif str_replace_in(_d[_r['id']], _r['old'], _r['new']): _ok = True; _dirty.add(_f)
        if _ok: _lc += 1
        else: _still.append(('cfix', _r.get('_b'), _r['id'], _r['old'][:30]))
    for _f in _dirty: json.dump(_files[_f], open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
    _kb = [k for k in (log.get('보강 못 붙임') or []) if not (k[0] == 'cfix' and any(k[1] == _r.get('_b') and k[2] == _r['id'] and k[3] == _r['old'][:30] for _r in _LATECF))] + _still
    if _kb: log['보강 못 붙임'] = _kb
    else: log.pop('보강 못 붙임', None)
    log['늦은 cfix 다시 붙임'] = _lc
# 2027-01-02: 사람으로 소개한 자리는 사람 이름으로 되돌린다(‘목사 매튜 풀 주석은’ → ‘목사 매튜 풀은’, ‘엘리콧 주석이 엮은’ → ‘엘리콧이 엮은’)
def _who2(o, n):
    if isinstance(o, str):
        t = re.sub(r'((?:목사|주교|감독|주석가|학자)(?: 찰스)? (?:엘리콧|매튜 풀)) 주석(?=\(|[은이과도의]|[ ,·])', r'\1', o)
        t = t.replace('엘리콧 주석이 엮은', '엘리콧이 엮은')
        t = t.replace('펄핏', '풀핏')   # 이름 통일
        t = re.sub(r'(\d+(?:–\d+)?세기 [^.,“‘’”]{2,24}?) \1', r'\1', t)   # 소개말이 두 번 겹친 곳
        if t != o: n[0] += 1
        return t
    if isinstance(o, list): return [_who2(x, n) for x in o]
    if isinstance(o, dict): return {k: (json.loads(json.dumps(v, ensure_ascii=False).replace('펄핏', '풀핏')) if k == 'src' else _who2(v, n)) for k, v in o.items()}
    return o
_n2 = [0]
for _f in sorted(glob.glob(f'{OUTB}/nt/*.json')) + sorted(glob.glob(f'{OUTB}/x/*.json')):
    _d = json.load(open(_f)); _d2 = _who2(_d, _n2)
    if _d2 != _d: json.dump(_d2, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
log['사람으로 소개한 이름 되돌림'] = _n2[0]

GK = mod('grko', f'{R}/notes7/grko.py'); log['헬라어 한글 읽기 붙임'] = GK.run(APP)   # 12-19 사용자: 헬라어만 쓰고 읽기 빠진 곳
PA = mod('para', f'{R}/notes7/para.py'); log['문단 나눔'] = PA.run(APP)
# 12-27 사용자: “어떤 게 깊이 푼 건지 잘 모르겠어” → 그 절에서 직접 깊이 푼 카드(본문 해설이 있는 카드, 사전·이어 보기 제외)의 id를 장마다 dp 에 적는다. 앱이 실선 밑줄로 그린다.
_ndp = 0
for _f in sorted(glob.glob(f'{OUTB}/x/[0-9][0-9].json')):
    _d = json.load(open(_f)); _nf = _f.replace('/x/', '/nt/')
    _N = json.load(open(_nf)) if os.path.exists(_nf) else {}
    def _deep(i):
        c = _N.get(i)
        if not c or i.startswith('bg-') or '-dict-' in i: return False
        n = sum(len(q) for s_ in (c.get('bl') or []) for it in (s_.get('it') or [s_]) for q in (it.get('p') or []) if isinstance(q, str))
        return n >= 300
    for _c, _ch in _d.items():
        if not isinstance(_ch, dict) or 'ln' not in _ch: continue
        _s = sorted({a[0] for arr in _ch['ln'].values() for a in arr if (len(a) < 4 or not a[3]) and _deep(a[0])})
        if _s: _ch['dp'] = _s; _ndp += len(_s)
        else: _ch.pop('dp', None)
    json.dump(_d, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
log['깊이 푼 카드 표시(dp)'] = _ndp
# 12-27 사용자: 켈러 밑줄에 왜 주목하는지 설명이 없다 → 창세기~사무엘상(옛 꼴 카드)의 관점·까닭도 kw 로 넘긴다(원본 notes3/out 의 kp 칸)
_nkw = 0; _KW = {}
for _f in glob.glob(f'{R}/notes3/out/sw-*.json'):
    try: _o = json.load(open(_f))
    except Exception: continue
    _k = _o.get('kp')
    if isinstance(_k, dict) and _k.get('why') and not re.search('꾸러미|묶음|이 카드는|작업자|총괄|장부', _k['why']):
        _KW.setdefault(_o.get('b'), []).append((_o.get('c'), _o.get('link') or _o['id'], _k.get('t') or '', _k['why']))
for _b, _L in _KW.items():
    _f = f'{OUTB}/x/{_b:02d}.json'
    if not os.path.exists(_f): continue
    _d = json.load(open(_f))
    for _c, _i, _t, _w in _L:
        _ch = _d.get(str(_c))
        if not _ch or not any(_i in v for v in (_ch.get('kp') or {}).values()): continue
        if _i not in _ch.setdefault('kw', {}): _ch['kw'][_i] = [_t, _w]; _nkw += 1
    json.dump(_d, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
log['켈러 까닭(옛 카드, kw)'] = _nkw
# 12-28: 켈러 표시(kp) 옮기기·떼기. notes7/nt/kpfix/{묶음}.jsonl {b, c, v, id, to?: 옮길 절, term?: 그 절 그 밑줄에 지금 걸린 카드로 바꿈(까닭 줄도 함께)}. 카드 연결을 끊은 자리에 초록만 남는 것을 막는다
_kpn = 0; _kpbad = []; _KPM = {}   # _KPM: 까닭 줄이 옮겨 간 새 카드(옛 id 로 적힌 kwfix 가 따라가게)
for _f in sorted(glob.glob(f'{R}/notes7/nt/kpfix/*.jsonl')):
    if os.path.basename(_f)[:-6] not in KDONE: continue
    for _l in open(_f):
        if not _l.strip(): continue
        _r = json.loads(_l); _xf = f'{OUTB}/x/{_r["b"]:02d}.json'; _d = json.load(open(_xf)); _ch = _d.get(str(_r['c'])) or {}
        _kp = _ch.get('kp') or {}; _v = str(_r['v'])
        if _r['id'] not in _kp.get(_v, []): _kpbad.append((_r['c'], _r['v'], _r['id'])); continue
        _t = _r['id']; _tv = str(_r.get('to') or _v)
        if _r.get('term'):
            _t = next((a[0] for a in _ch['ln'].get(_tv, []) if a[1] == _r['term']), None)
            if not _t: _kpbad.append((_r['c'], _r['v'], _r['term'])); continue
        _kp[_v].remove(_r['id'])
        if not _kp[_v]: del _kp[_v]
        if _r.get('to') or _r.get('term'):
            if _t not in _kp.setdefault(_tv, []): _kp[_tv].append(_t)
            if _t != _r['id'] and _r['id'] in (_ch.get('kw') or {}): _ch['kw'][_t] = _ch['kw'].pop(_r['id']); _KPM[(_r['b'], str(_r['c']), _r['id'])] = _t
        _kpn += 1; json.dump(_d, open(_xf, 'w'), ensure_ascii=False, separators=(',', ':'))
log['켈러 표시 고침(kpfix)'] = f'{_kpn}, 못 찾음 {_kpbad}'
# 12-27: 켈러 까닭(kw) 한 줄 고침. notes7/nt/kwfix/{묶음}.jsonl {b, c, id, old, new} (new 가 비면 그 줄을 뺀다). 카드를 고친 뒤 까닭 줄이 어긋나던 문제
_kwn = 0; _kwbad = []
for _f in sorted(glob.glob(f'{R}/notes7/nt/kwfix/*.jsonl'), key=lambda f: (not os.path.basename(f).startswith('ntx'), f)):   # 총괄 묶음(ntx)이 먼저: 확인 작업자는 그 뒤 글자를 보고 쓴다
    if os.path.basename(_f)[:-6] not in KDONE: continue
    for _l in open(_f):
        if not _l.strip(): continue
        _r = json.loads(_l); _xf = f'{OUTB}/x/{_r["b"]:02d}.json'; _d = json.load(open(_xf)); _kw = (_d.get(str(_r['c'])) or {}).get('kw') or {}
        if _r['id'] not in _kw: _r['id'] = _KPM.get((_r['b'], str(_r['c']), _r['id']), _r['id'])
        _e = _kw.get(_r['id'])
        if not _e or _r['old'] not in _e[1]: _kwbad.append((_r['c'], _r['id'], _r['old'][:20])); continue
        if _r.get('drop'): del _kw[_r['id']]
        else:
            _e[1] = _e[1].replace(_r['old'], _r['new'], 1)
            if _r.get('k'): _e[0] = _r['k']   # 관점 기호가 깨진 줄
        _kwn += 1; json.dump(_d, open(_xf, 'w'), ensure_ascii=False, separators=(',', ':'))
log['켈러 까닭 고침(kwfix)'] = f'{_kwn}, 못 찾음 {_kwbad}'
# 12-28: 같은 원어(미후츠 라마하네)가 ‘진 밖’과 ‘진영 밖’으로 갈려 있던 것을 ‘진영 밖’으로 맞춘다(본문·카드·연결 설명·절 풀이). 개역을 인용한 문장과 krv 칸, 출처 칸은 그대로 둔다
_JB = re.compile(r'(?<![가-힣])진 밖'); _njb = 0
def _jb(o, key=None):
    global _njb
    if isinstance(o, str):
        if key in ('krv', 'src', 'was') or not _JB.search(o): return o
        ps = re.split(r'(?<=[.!?])(\s+)', o)
        for i, q in enumerate(ps):
            if '개역' in q: continue
            ps[i], n = _JB.subn('진영 밖', q); _njb += n
        return ''.join(ps)
    if isinstance(o, list): return [_jb(a, key) for a in o]
    if isinstance(o, dict): return {k: _jb(v, k) for k, v in o.items()}
    return o
if 'ntx02004' in KDONE:
    for _f in sorted(glob.glob(f'{OUTB}/mz/*.json') + glob.glob(f'{OUTB}/nt/*.json') + glob.glob(f'{OUTB}/x/*.json')):
        _t = open(_f).read()
        if not _JB.search(_t): continue
        _d = json.loads(_t); json.dump(_jb(_d), open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
log['‘진 밖’ → ‘진영 밖’'] = _njb

# 12-29: 주석가 존 길(John Gill)이 ‘길은’으로만 적혀 걷는 길로 읽히던 것(레 5장 처음 읽는 사람이 잡음). 문장 첫머리의 ‘길은/과/도/의’와, 주석가로만 쓰이는 ‘길이 …’만 ‘존 길’로 바꾼다.
import re as _re2
_GP = _re2.compile(r"(?:(?<=^)|(?<=[.!?] )|(?<=[.!?][’”)] )|(?<=[’”)] )|(?<=, )|(?<=\n))길(은|도|의|과)(?= )")
_GI = _re2.compile(r"(?:(?<=^)|(?<=[.!?] )|(?<=[’”)] )|(?<=, )|(?<=[(]))길이(?= (?:지적|말한|말하는|전하는|소개|꼽은|든 |언급|고른|근거로|이렇게 읽는|이방인으로|넓힌|여기서 메시아|시리아어|이 연결|그렇게 읽|이 점을|이 방향|두 가능성|신 24:1))")
_GX = {'ot-30-009-0817', 'ot-15-007-0078', 'nt-44-09-0591', 'ot-32-001-0822', 'ot-20-003-0381'}   # 정말 길 이야기인 카드
def _gs(o):
    if isinstance(o, str): yield o
    elif isinstance(o, list):
        for a in o: yield from _gs(a)
    elif isinstance(o, dict):
        for a in o.values(): yield from _gs(a)
_ngl = 0
def _gfix(o):
    global _ngl
    if isinstance(o, str):
        o, a = _GP.subn(lambda m: '존 길' + m.group(1), o); o, b = _GI.subn('존 길이', o)
        o = o.replace('존 길과 풀은', '존 길과 매튜 풀은').replace('존 길과 풀도', '존 길과 매튜 풀도'); _ngl += a + b
        return o
    if isinstance(o, list): return [_gfix(a) for a in o]
    if isinstance(o, dict): return {k: (_gfix(a) if k != 'src' else a) for k, a in o.items()}
    return o
for _f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
    _d = json.load(open(_f)); _ch = False
    for _i, _c in _d.items():
        _t = ' '.join(_gs(_c))
        if _i in _GX or not ('존 길' in _t or 'Gill' in _t or _re2.search(r'길 ?주석|길 \d', _t)): continue
        _n = _gfix(_c)
        if _n != _c: _d[_i] = _n; _ch = True
    if _ch: json.dump(_d, open(_f, 'w'), ensure_ascii=False, separators=(',', ':'))
log['‘길은’ → ‘존 길은’'] = _ngl
for k, v in log.items(): print(k, ':', v)
