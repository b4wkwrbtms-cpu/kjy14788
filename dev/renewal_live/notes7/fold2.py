import json,os,shutil,sys
# 검증자 2차 고침({v,term,old,new})을 쓴 사람의 nt/new 에 접어 넣기
def walk(o,f):
    if isinstance(o,str): return f(o)
    if isinstance(o,list): return [walk(x,f) for x in o]
    if isinstance(o,dict): return {k:walk(v,f) for k,v in o.items()}
    return o
os.makedirs('nt/_folded',exist_ok=True)
N=sys.argv[1]
for p in sys.argv[2:]:
    W=f'nt/new/ntw42001{p}.jsonl'; rows=[json.loads(l) for l in open(W) if l.strip()]; f=f'nt/cfix/ntv42001{p}_'+N+'.jsonl'; bad=0
    for l in open(f):
        if not l.strip(): continue
        c=json.loads(l); n=[0]
        def rep(s):
            if c['old'] in s: n[0]+=s.count(c['old']); return s.replace(c['old'],c['new'])
            return s
        cand=[r for r in rows if r['v']==c.get('v') and r['term']==c.get('term')] or [r for r in rows if r['v']==c.get('v')]
        for r in cand:
            if n[0]: break
            if r.get('link'): r['why']=rep(r.get('why',''))
            else: r['card']=walk(r['card'],rep)
        if n[0]!=1: bad+=1; print('안 맞음',p,c.get('v'),c.get('term'),n[0],c['old'][:40])
    open(W,'w').write('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n')
    shutil.move(f,f'nt/_folded/cfix_ntv42001{p}_'+N+'.jsonl'); print(p,'접음, 안 맞음',bad)
