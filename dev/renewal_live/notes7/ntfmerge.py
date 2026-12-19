# 마감 정리(ntf) 묶음끼리 겹친 고침 정리 (12-20). 원본은 nt/_ntf_orig/ 에 남긴다.
# ① 빌드 버그로 보강(ntk) 문단을 못 본 카드(/tmp/aff.json 의 aff)에 낸 add 줄은 뺀다(다시 보고 따로 정리).
# ② 이 책 카드의 add·cfix 는 그 카드 장을 맡은 묶음 것만 남긴다. 다른 책 카드는 먼저 낸 묶음 것만.
import json, glob, os, re, shutil, collections
R = '/home/claude/renewal/notes7/nt'
aff = set(json.load(open('/tmp/aff.json'))['aff'])
os.makedirs(f'{R}/_ntf_orig', exist_ok=True)
B = sorted({os.path.basename(f)[:-6] for f in glob.glob(f'{R}/*/ntf40_*.jsonl') if not (f.endswith('ntf40_29_29.jsonl') or f.endswith('ntf40_30_30.jsonl'))}, key=lambda x: int(x.split('_')[1]))
def rng(b): _, a, z = b.split('_'); return int(a), int(z)
def home(cid):
    m = re.match(r'^n[tn]-40-0*(\d+)-', cid)
    if not m: return None
    c = int(m.group(1))
    return next((b for b in B if rng(b)[0] <= c <= rng(b)[1]), None)
stat = collections.Counter()
first = {}
for kind in ('add', 'cfix'):
    for b in B:
        f = f'{R}/{kind}/{b}.jsonl'
        if not os.path.exists(f): continue
        shutil.copy(f, f'{R}/_ntf_orig/{kind}_{b}.jsonl') if not os.path.exists(f'{R}/_ntf_orig/{kind}_{b}.jsonl') else None
        rows = [json.loads(l) for l in open(f'{R}/_ntf_orig/{kind}_{b}.jsonl') if l.strip()]
        keep = []
        for r in rows:
            cid = r.get('id', '')
            if kind == 'add' and cid in aff: stat['뺌: 보강 못 본 카드 add'] += 1; continue
            if kind == 'cfix':   # 문장 고침은 다 남기고 같은 (카드, old) 만 한 번
                if (cid, r.get('old')) in first: stat['뺌: 같은 문장 고침 겹침'] += 1; continue
                first[(cid, r.get('old'))] = b; keep.append(r); continue
            h = home(cid)
            if h and h != b: stat[f'뺌: 다른 묶음 장 카드 {kind}'] += 1; continue
            if not h:
                owner = first.setdefault((kind, cid), b)
                if owner != b: stat[f'뺌: 다른 책 카드 겹침 {kind}'] += 1; continue
            keep.append(r)
        open(f, 'w').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in keep)); stat[f'남김 {kind}'] += len(keep)
print(dict(stat))
