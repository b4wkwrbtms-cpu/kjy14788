# 옛 책(창~삼상) 장 꾸러미. python3 oldpk.py <빌드 bible 폴더> 책 장 [책 장 …] → nt/probe/pBBCCC.json
# '이 장 카드' = id 가 이 장 것(ot|sw|nt|nn-BB-CCC-)이거나, 맨 처음 걸린 곳이 이 장인 카드(사전 카드 bg-·…-dict- 는 뺌). 12-27
import json, glob, re, sys, collections
R = '/home/claude/renewal'; O = sys.argv[1]
ALL = {}
for f in glob.glob(f'{O}/nt/*.json'): ALL.update(json.load(open(f)))
names = json.load(open(f'{R}/tools/book_names.json'))
where = collections.defaultdict(set)   # 카드 → (책, 장) 모음(전 책)
for f in sorted(glob.glob(f'{O}/x/*.json')):
    bb = int(f.split('/')[-1][:2])
    for c, ch in json.load(open(f)).items():
        if isinstance(ch, dict):
            for ls in ch.get('ln', {}).values():
                for l in ls: where[l[0]].add((bb, int(c)))
a = sys.argv[2:]
for b, c in zip(map(int, a[0::2]), map(int, a[1::2])):
    x = json.load(open(f'{O}/x/{b:02d}.json'))[str(c)]; mz = json.load(open(f'{O}/mz/{b:02d}.json'))[c - 1]['v']
    krv = json.load(open(f'{R}/app/bible/krv/{b:02d}.json'))[c - 1]; kv = krv['v'] if isinstance(krv, dict) else krv
    def mine(i):
        if re.match(rf'(ot|sw|nt|nn)-{b:02d}-0*{c}-', i): return True
        z = re.match(r'(?:ot|sw|nt|nn)-(\d\d)-(\d{3})-', i)
        if z and (int(z[1]), int(z[2])) in where[i]: return False   # 이름의 장에도 걸려 있으면 그 장만 맡음(12-28, 두 사람이 같은 카드를 고치던 문제)
        if re.match(r'bg-|.*-dict-', i): return False
        return min(where[i]) == (b, c)   # 여러 장에 걸린 카드는 맨 처음 걸린 장에서 봄
    own = {}; verses = []
    for v in range(1, len(mz) + 1):
        L = []
        for l in x['ln'].get(str(v), []):
            cd = ALL.get(l[0]) or {}; m = mine(l[0])
            if m: own[l[0]] = cd
            L.append({'밑줄': l[1], 'card': l[0], '이 장 카드': m, '연결 설명': l[3] if len(l) > 3 else '', '카드 제목': cd.get('t'), '카드 요점': cd.get('s')})
        verses.append({'v': v, '본문': mz[v - 1], '개역한글': kv[v - 1], '밑줄': L, '절 풀이': x.get('vn', {}).get(str(v), [])})
    pk = {'책': names[b - 1], 'b': b, 'c': c, 'verses': verses, '이 장 카드 전문': own, '장 머리': {k: x.get(k) for k in ('t', 'g', 'one', 'q') if x.get(k)}}
    p = f'{R}/notes7/nt/probe/p{b:02d}{c:03d}.json'; json.dump(pk, open(p, 'w'), ensure_ascii=False, indent=1)
    print(p, len(open(p).read()), '이 장 카드', len(own), '절', len(mz))
