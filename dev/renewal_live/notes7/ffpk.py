# 12-12 원어 해설 다시 쓰기(formfix) 꾸러미 만들기.
# 사용: python3 notes7/ffpk.py plan   → notes7/ff/plan.json (책 순서, 60장씩)
#       python3 notes7/ffpk.py ffNNN  → notes7/ff/pk/ffNNN.json
import json, glob, re, sys, os
R = '/home/claude/renewal'
sys.path.insert(0, f'{R}/notes7')
import forms as FM
G = re.compile(r'(?<![가-힣])(니팔|피엘|푸알|히필|호팔|히트파엘|힛파엘|포엘|폴렐|필펠|파엘|하펠|아펠|칼 (수동 )?(완료|미완료|부정사|분사|명령형)|미완료|완료형|와익톨|바브 (연속|완료)|와우 연속|부정사|분사|명령형|지시형|청유형|연계형|쌍수|접미 대명사|아오리스트|부정과거|과거완료|현재완료|중간태|수동태|가정법|기원법|직설법)|[\u0590-\u05FF\u0370-\u03FF\u1F00-\u1FFF]')
NT = f'{R}/notes7/ff/nt_pre'


def targets():
    out = []; seen = set()
    for f in sorted(glob.glob(f'{NT}/*.json')):
        b = int(os.path.basename(f)[:2])
        for cid, c in json.load(open(f)).items():
            if not isinstance(c, dict) or c.get('link') or cid in seen: continue
            if cid.startswith('sw-') and int(cid[3:5]) != b: continue   # 다른 책에 실어 준 sw 사본
            if not cid.startswith(('sw-', 'bg-')) and re.match(r'[a-z]+-(\d\d)-', cid) and int(re.match(r'[a-z]+-(\d\d)-', cid).group(1)) != b: continue   # 다른 책에 실어 준 사본은 건너뜀
            ps = [p for bl in c.get('bl') or [] for it in bl.get('it') or [] for p in it.get('p') or [] if isinstance(p, str)]
            if any(G.search(p) for p in ps) or (c.get('k') == 'hebrew' and c.get('tm')): out.append((b, cid)); seen.add(cid)
    return out


def plan():
    old = json.load(open(f'{R}/notes7/ff/plan.json')) if os.path.exists(f'{R}/notes7/ff/plan.json') else {}
    keep = {k: v for k, v in old.items() if os.path.exists(f'{R}/notes7/ff/pk/{k}.json')}   # 이미 띄운 묶음은 그대로
    taken = {cid for v in keep.values() for _, cid in v}
    t = [x for x in targets() if x[1] not in taken]; P = []; cur = []; cb = None
    for b, cid in t:
        if cur and (b != cb and len(cur) >= 30 or len(cur) >= 60): P.append(cur); cur = []
        cur.append([b, cid]); cb = b
    if cur: P.append(cur)
    plan = dict(keep); n0 = len(keep)
    plan.update({f'ff{n0 + i + 1:03d}': p for i, p in enumerate(P)})
    json.dump(plan, open(f'{R}/notes7/ff/plan.json', 'w'), ensure_ascii=False)
    print('남은', len(t), '장 / 전체', len(plan), '묶음')


def where(b):
    X = json.load(open(f'{R}/app/bible/x/{b:02d}.json')); W = {}
    for c, cx in X.items():
        if not isinstance(cx, dict) or not c.isdigit(): continue
        for v, ls in (cx.get('ln') or {}).items():
            for l in ls: W.setdefault(l[0], []).append((int(c), int(v)))
    return W


def pk(fid):
    plan = json.load(open(f'{R}/notes7/ff/plan.json')); items = plan[fid]; out = []
    cache = {}
    for b, cid in items:
        if b not in cache:
            cache[b] = (json.load(open(f'{NT}/{b:02d}.json')), where(b), json.load(open(f'{R}/app/bible/mz/{b:02d}.json')),
                        json.load(open(f'/home/claude/kjy14788/bible/krv/{b:02d}.json')))
        nt, W, mz, krv = cache[b]; c = nt[cid]
        vs = W.get(cid) or []
        m = re.match(r'sw-\d\d-(\d{3})-(\d{3})', cid)
        if m and (int(m.group(1)), int(m.group(2))) not in vs: vs = [(int(m.group(1)), int(m.group(2)))] + vs
        vs = sorted(set(vs))[:4]
        verses = []
        for ch, v in vs:
            try: our = mz[ch - 1]['v'][v - 1]
            except Exception: our = ''
            try: kr = krv[ch - 1][v - 1]
            except Exception: kr = ''
            try:
                ws = FM.words(b, ch, v)
                orig = [[w[0], w[1], (FM.he_label(w[2]) if b < 40 else FM.gr_label(w[2], w[1]))] for w in ws]
            except Exception as e: orig = f'원어 자료 못 읽음 {e}'
            verses.append({'c': ch, 'v': v, '우리 본문': our, '개역한글': kr, '원어(낱말, 사전형/번호, 형태 풀이)': orig})
        paras = []
        for i, bl in enumerate(c.get('bl') or []):
            for j, it in enumerate(bl.get('it') or []):
                for k, p in enumerate(it.get('p') or []):
                    if isinstance(p, str): paras.append({'idx': f'{i}.{j}.{k}', 'h': it.get('h') or bl.get('s') or '', 'target': bool(G.search(p)) or (c.get('k') == 'hebrew' and i == 0 and j == 0), 'text': p})
        out.append({'id': cid, 'b': b, 'k': c.get('k'), 'title': c.get('t'), 'summary': c.get('s'), 'tm': c.get('tm'), 'verses': verses, 'paras': paras})
    os.makedirs(f'{R}/notes7/ff/pk', exist_ok=True)
    json.dump({'id': fid, 'cards': out}, open(f'{R}/notes7/ff/pk/{fid}.json', 'w'), ensure_ascii=False, indent=1)
    print(fid, len(out), '장', sum(1 for c in out for p in c['paras'] if p['target']), '문단')


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'plan': plan()
    else:
        for x in sys.argv[1:]: pk(x)
