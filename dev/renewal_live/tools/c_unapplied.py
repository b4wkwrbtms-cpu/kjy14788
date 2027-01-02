# 안 붙은 cfix 찾기: python3 tools/c_unapplied.py 04   (시험 빌드 로그의 못 찾은 줄 가운데 그 책 것; new 가 이미 글에 있으면 빼고 보여 줌)
import re,json,glob,sys
B=sys.argv[1];log=open('/tmp/ovB.log').read();N='notes7/nt'
T={}
def w(o):
    if isinstance(o,dict):
        for k,v in o.items():
            if isinstance(v,dict) and re.match(r'^[a-z0-9]+-',k): T.setdefault(k,json.dumps(v,ensure_ascii=False))
            w(v)
    elif isinstance(o,list):
        for v in o:
            if isinstance(v,dict) and isinstance(v.get('id'),str):T.setdefault(v['id'],json.dumps(v,ensure_ascii=False))
            w(v)
for f in glob.glob('/tmp/ovT/bible/**/*.json',recursive=True):
    try:w(json.load(open(f)))
    except Exception:pass
for x,i,o in re.findall(r"\('cfix', '(nt[vx]%s\w*)', '([^']+)', '([^']*)'\)"%B,log):
    for l in open(f'{N}/cfix/{x}.jsonl'):
        r=json.loads(l)
        if r['id']==i and r['old'].startswith(o):
            new=json.dumps(r['new'],ensure_ascii=False)[1:-1]
            t=T.get(i,'')
            st='이미' if new and new in t else ('카드없음' if not t else '안붙음')
            if st!='이미': print(st,x,i,'\n  OLD',r['old'][:220],'\n  NEW',r['new'][:220])
