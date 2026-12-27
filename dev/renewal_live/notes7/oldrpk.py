# 옛 책 장의 처음 읽는 사람 꾸러미. python3 oldrpk.py <빌드 bible> 책 장 [책 장 …] → nt/oner/ntrBBCCCa.json (onevpk 와 같은 꼴). 12-27
import json, glob, sys
R = '/home/claude/renewal'; N = f'{R}/notes7'; sys.path.insert(0, N); import ulqa
O = sys.argv[1]; ALL = {}
for f in glob.glob(f'{O}/nt/*.json'): ALL.update(json.load(open(f)))
a = sys.argv[2:]
for b, c in zip(map(int, a[0::2]), map(int, a[1::2])):
    mz = json.load(open(f'{O}/mz/{b:02d}.json'))[c - 1]['v']; X = json.load(open(f'{O}/x/{b:02d}.json'))[str(c)]
    S = ulqa._shown(mz, X['ln']); rd = []
    for v in range(1, len(mz) + 1):
        ls = []
        for l in S.get(v, []):
            cd = ALL.get(l[0]) or {}; w = l[3] if len(l) > 3 else ''
            ls.append({'밑줄': l[1], '맨 먼저': w or cd.get('s'), '그 아래': ([cd.get('t'), cd.get('s')] if w else []) + [p for sec in (cd.get('bl') or [])[:1] for it in sec['it'] for p in it.get('p') or []]})
        rd.append({'v': v, '본문': mz[v - 1], '누르면': ls})
    fid = f'ntr{b:02d}{c:03d}a'; json.dump({'id': fid, '절': rd}, open(f'{N}/nt/oner/{fid}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(fid, len(rd), '절', sum(len(r['누르면']) for r in rd), '밑줄')
