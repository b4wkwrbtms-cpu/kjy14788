# 검증자의 id 기반 고침(nt/cfix·src·new/{검증 묶음})을 쓴 사람의 nt/new/{쓴 묶음}에 접어 넣기
# python3 fold1.py <시험 빌드 bible> <책> <장> <쓴 묶음> <검증 묶음> [<검증 묶음> …]
import json,os,shutil,sys
B,b,c,W=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4]; VS=sys.argv[5:]
def walk(o,f):
    if isinstance(o,str): return f(o)
    if isinstance(o,list): return [walk(x,f) for x in o]
    if isinstance(o,dict): return {k:walk(v,f) for k,v in o.items()}
    return o
os.makedirs('nt/_folded',exist_ok=True)
x=json.load(open(f'{B}/x/{b:02d}.json'))[c]; home={}
for v,ls in x['ln'].items():
    for l in ls:
        if len(l)<4 or not l[3]: home.setdefault(l[0],(int(v),l[1]))
P=f'nt/new/{W}.jsonl'; rows=[json.loads(l) for l in open(P) if l.strip()]
def card_row(cid):
    if cid not in home: return None
    v,t=home[cid]; r=[r for r in rows if not r.get('link') and r['v']==v and r['term']==t]; return r[0] if len(r)==1 else None
for V in VS:
    f=f'nt/cfix/{V}.jsonl'
    if os.path.exists(f):
        for l in open(f):
            if not l.strip(): continue
            c_=json.loads(l); n=[0]
            def rep(s):
                if c_['old'] in s: n[0]+=s.count(c_['old']); return s.replace(c_['old'],c_['new'])
                return s
            r=card_row(c_.get('id','')) 
            if r is None:   # v/term 꼴이거나 내 카드가 아님
                cand=[r_ for r_ in rows if r_['v']==c_.get('v') and r_['term']==c_.get('term')] or [r_ for r_ in rows if r_['v']==c_.get('v')]
                for r_ in cand:
                    if n[0]: break
                    if r_.get('link'): r_['why']=rep(r_.get('why',''))
                    else: r_['card']=walk(r_['card'],rep)
            else: r['card']=walk(r['card'],rep)
            if n[0]!=1: print('안 맞음',V,c_.get('id') or c_.get('v'),n[0],c_['old'][:40])
        shutil.move(f,f'nt/_folded/cfix_{V}.jsonl')
    f=f'nt/src/{V}.jsonl'
    if os.path.exists(f):
        for l in open(f):
            c_=json.loads(l); r=card_row(c_['id'])
            if r: r['card']['src']=c_['src']
            else: print('src 못 찾음',c_['id'])
        shutil.move(f,f'nt/_folded/src_{V}.jsonl')
    f=f'nt/new/{V}.jsonl'
    if os.path.exists(f):
        for l in open(f):
            c_=json.loads(l); r=[r_ for r_ in rows if r_.get('link') and r_['v']==c_['v'] and r_['term']==c_['term']]
            if len(r)==1: r[0]['why']=c_['why']
            else: print('link 못 찾음',c_['v'],c_['term'])
        shutil.move(f,f'nt/_folded/new_{V}.jsonl')
open(P,'w').write('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n'); print(W,'접음')
