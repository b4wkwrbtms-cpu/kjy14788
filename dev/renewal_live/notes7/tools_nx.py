# 총괄 묶음 new/ntx04003.jsonl 의 글자 고치기: python3 tools_nx.py 장 절 "옛" "새"
import json,sys
f='/home/claude/renewal/notes7/nt/new/ntx04003.jsonl';c,v,o,n=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],sys.argv[4]
R=[json.loads(l) for l in open(f)];k=0
for r in R:
    if (r['c'],r['v'])==(c,v):
        for d,q in ((r,'why'),(r.get('card') or {},'s'),(r.get('card') or {},'t')):
            if o in d.get(q,''): d[q]=d[q].replace(o,n);k+=1
assert k==1,k
open(f,'w').writelines(json.dumps(r,ensure_ascii=False)+'\n' for r in R);print('고침',c,v)
