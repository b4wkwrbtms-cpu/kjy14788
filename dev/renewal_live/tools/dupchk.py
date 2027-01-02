# 한 카드 안에 같은 문장이 두 번 나오는 곳: python3 tools/dupchk.py 바탕 [책두자리]
import json,glob,re,sys
nt={}
for f in glob.glob(sys.argv[1]+'/nt/*.json'): nt.update(json.load(open(f)))
B=sys.argv[2] if len(sys.argv)>2 else None
ids=None
if B:
    x=json.load(open(f'{sys.argv[1]}/x/{B}.json')); ids={l[0] for c in x.values() for ls in c.get('ln',{}).values() for l in ls}
def P(o):
    if isinstance(o,dict):
        for k,v in o.items():
            if k in('src','w'):continue
            yield from P(v)
    elif isinstance(o,list):
        for v in o: yield from P(v)
    elif isinstance(o,str): yield o
n=0
for i,c in nt.items():
    if ids is not None and i not in ids: continue
    seen={}
    for p in P(c.get('bl',c)):
        for s in re.split(r'(?<=[.?!])\s+',p):
            k=re.sub(r'[\s‘’“”]|주석','',s)
            if len(k)<22: continue
            if k in seen: n+=1; print(i,'|',s[:140])
            seen[k]=1
print('겹친 문장',n)
