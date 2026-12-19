# 12-19 신약 장별 마무리(본문 절마다 원어 대조 + 원어 해설 다시 쓰기) 꾸러미.
# 사용: python3 notes7/ntpk.py plan          → notes7/nt/plan.json (장 단위 묶음)
#       python3 notes7/ntpk.py ntNNN [...]   → notes7/nt/pk/ntNNN.json
#       python3 notes7/ntpk.py try ID 48:3,40:9 → 시험 꾸러미
import json, os, re, sys
R = '/home/claude/renewal'
sys.path.insert(0, f'{R}/notes7')
import forms as FM
import ffpk as FF
O = f'{R}/notes7/nt'
NAMES = json.load(open(f'{R}/book_names.json'))


def ff_targets():
    """신약 formfix 대상(아직 안 한 것) → {카드 id: (b, 첫 장)}"""
    P = json.load(open(f'{R}/notes7/ff/plan.json')); D = set(json.load(open(f'{R}/notes7/ff/done.json')))
    out = {}; W = {}
    for k, v in P.items():
        if k in D: continue
        for b, cid in v:
            if b < 40: continue
            if b not in W: W[b] = FF.where(b)
            vs = sorted(W[b].get(cid) or [])
            m = re.match(r'[a-z]+-\d\d-(\d\d\d?)-', cid)
            ch = vs[0][0] if vs else (int(m.group(1)) if m else 1)
            out[cid] = (b, ch)
    return out


def plan(per=3):
    mzl = {b: len(json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))) for b in range(40, 67)}
    P = {}; n = 0; cur = []; nv = 0
    for b in range(40, 67):
        mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
        for c in range(1, mzl[b] + 1):
            cur.append([b, c]); nv += len(mz[c - 1]['v'])
            if nv >= 75 or len(cur) >= per:
                n += 1; P[f'nt{n:03d}'] = cur; cur = []; nv = 0
        if cur and (nv >= 40 or b == 66): n += 1; P[f'nt{n:03d}'] = cur; cur = []; nv = 0
    if cur: n += 1; P[f'nt{n:03d}'] = cur
    os.makedirs(O, exist_ok=True)
    json.dump(P, open(f'{O}/plan.json', 'w'), ensure_ascii=False)
    print(len(P), '묶음', sum(len(v) for v in P.values()), '장')


def covered():
    """이미 끝낸 신약 묶음(done.json 의 nt*)이 다룬 장과 다시 쓴 카드"""
    D = [b for b in json.load(open(f'{R}/notes7/ff/done.json')) if b.startswith('nt')]
    chs = set(); cards = set()
    for b in D:
        try: chs |= {(c['b'], c['c']) for c in json.load(open(f'{O}/pk/{b}.json'))['chapters']}
        except Exception: pass
        p = f'{R}/notes7/formfix/{b}.jsonl'
        if os.path.exists(p): cards |= {json.loads(l)['id'] for l in open(p) if l.strip()}
    return chs, cards


def pk(fid, chs):
    CH, CD = covered()
    chs = [x for x in chs if tuple(x) not in CH]
    T = {k: v for k, v in ff_targets().items() if k not in CD}; out = {'id': fid, 'chapters': [], 'cards': [], 'refcards': []}
    for b, c in chs:
        mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))[c - 1]['v']
        krv = json.load(open(f'{R}/app/bible/krv/{b:02d}.json'))[c - 1]
        X = json.load(open(f'{R}/app/bible/x/{b:02d}.json')).get(str(c), {})
        vs = []
        for i, now in enumerate(mz):
            v = i + 1
            try:
                ws = FM.words(b, c, v); orig = [[w[0], w[1], FM.gr_label(w[2], w[1])] for w in ws]
            except Exception as e: orig = f'원어 자료 못 읽음 {e}'
            notes = [{k: n.get(k) for k in ('he', 'm', 'krv', 'gl', 'was', 'now', 't', 'pick') if n.get(k)} for n in (X.get('vn') or {}).get(str(v), [])]
            links = [l[:2] for l in (X.get('ln') or {}).get(str(v), [])]
            vs.append({'v': v, '지금': now, '개역한글': krv[i] if i < len(krv) else '', '원어': orig,
                       '절 풀이(이미 있음)': notes, '걸린 카드': links})
        out['chapters'].append({'b': b, 'book': NAMES[b - 1], 'c': c, 'verses': vs})
    mine = [cid for cid, (b, c) in T.items() if [b, c] in [list(x) for x in chs]]
    if mine:
        tmp = f'zz{fid}'
        P = json.load(open(f'{R}/notes7/ff/plan.json')); P[tmp] = [[T[c][0], c] for c in mine]
        json.dump(P, open(f'{R}/notes7/ff/plan.json', 'w'), ensure_ascii=False)
        try:
            FF.pk(tmp); out['cards'] = json.load(open(f'{R}/notes7/ff/pk/{tmp}.json'))['cards']
        finally:
            P.pop(tmp); json.dump(P, open(f'{R}/notes7/ff/plan.json', 'w'), ensure_ascii=False)
            os.remove(f'{R}/notes7/ff/pk/{tmp}.json')
    seen = set(mine)
    for ch in out['chapters']:
        b = ch['b']; NTJ = json.load(open(f'{R}/app/bible/nt/{b:02d}.json'))
        for vv in ch['verses']:
            for cid, term in vv['걸린 카드']:
                if cid in seen: continue
                seen.add(cid); c = NTJ.get(cid) or {}
                out['refcards'].append({'id': cid, 'term': term, 'title': c.get('t'), 'summary': c.get('s'), 'where': f"{ch['book']} {ch['c']}:{vv['v']}"})
    os.makedirs(f'{O}/pk', exist_ok=True)
    json.dump(out, open(f'{O}/pk/{fid}.json', 'w'), ensure_ascii=False, indent=1)
    print(fid, '장', len(chs), '절', sum(len(c['verses']) for c in out['chapters']), '다시 쓸 카드', len(out['cards']), '참고 카드', len(out['refcards']))


if __name__ == '__main__' and sys.argv[1:2] != ['r']:
    a = sys.argv[1:]
    if a[0] == 'plan': plan()
    elif a[0] == 'try': pk(a[1], [tuple(map(int, x.split(':'))) for x in a[2].split(',')])
    else:
        P = json.load(open(f'{O}/plan.json'))
        for x in a: pk(x, [tuple(t) for t in P[x]])


# ---- 12-19 밤: 신약 '층 전부' 리뉴얼 꾸러미 (ntrNNN). 이미 배포된 판(app)을 바탕으로 한 장에서 독자가 보는 층을 다 넣는다 ----
def newset():
    import glob as G
    s = set()
    for f in G.glob(f'{O}/rev/*.jsonl'):
        for l in open(f):
            if l.strip(): s.add(json.loads(l)['new'])
    return s


def rpk(fid, chs):
    NEW = newset(); out = {'id': fid, 'chapters': []}
    for b, c in chs:
        mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))[c - 1]['v']
        krv = json.load(open(f'{R}/app/bible/krv/{b:02d}.json'))[c - 1]
        X = json.load(open(f'{R}/app/bible/x/{b:02d}.json')).get(str(c), {})
        NTJ = json.load(open(f'{R}/app/bible/nt/{b:02d}.json'))
        vs = []
        for i, now in enumerate(mz):
            v = i + 1
            try:
                ws = FM.words(b, c, v); orig = [[w[0], w[1], FM.gr_label(w[2], w[1])] for w in ws]
            except Exception as e: orig = f'원어 자료 못 읽음 {e}'
            notes = []
            for j, n in enumerate((X.get('vn') or {}).get(str(v), [])):
                d = {k: n.get(k) for k in ('m', 'he', 'rd', 'gl', 'krv', 'was', 'now', 't', 'alt', 'pick', 'fm') if n.get(k) not in (None, '', [])}
                d['번호'] = j; d['이번 신약 작업에서 새로 씀'] = n.get('now') in NEW
                notes.append(d)
            cards = []
            for l in (X.get('ln') or {}).get(str(v), []):
                cd = NTJ.get(l[0]) or {}
                own = l[0].startswith(f'nt-{b:02d}') or l[0].startswith(f'nn-{b:02d}')
                cards.append({'id': l[0], '밑줄 낱말': l[1], '종류': l[2] if len(l) > 2 else '', '제목': cd.get('t'), '이 책 카드': own, '연결 설명': l[3] if len(l) > 3 else ''})
            vs.append({'v': v, '지금': now, '개역한글': krv[i] if i < len(krv) else '', '원어': orig, '절 풀이': notes, '밑줄 카드': cards,
                       '대화 표시': (X.get('sp') or {}).get(str(v))})
        head = {k: X.get(k) for k in ('t', 'q', 'g', 'one')}
        out['chapters'].append({'b': b, 'book': NAMES[b - 1], 'c': c, '장 머리': head, 'verses': vs})
    os.makedirs(f'{O}/rpk', exist_ok=True)
    json.dump(out, open(f'{O}/rpk/{fid}.json', 'w'), ensure_ascii=False, indent=1)
    nn = sum(len(v['절 풀이']) for ch in out['chapters'] for v in ch['verses']); old = sum(1 for ch in out['chapters'] for v in ch['verses'] for n in v['절 풀이'] if not n['이번 신약 작업에서 새로 씀'])
    nc = len({c['id'] for ch in out['chapters'] for v in ch['verses'] for c in v['밑줄 카드']})
    print(fid, '장', len(chs), '절', sum(len(c['verses']) for c in out['chapters']), '절 풀이', nn, '(예전', old, ')', '카드', nc)


if __name__ == '__main__' and sys.argv[1:2] == ['r']:
    P = json.load(open(f'{O}/plan.json'))
    for x in sys.argv[2:]:
        src = 'nt' + x[3:]
        rpk(x, [tuple(t) for t in P[src]])
