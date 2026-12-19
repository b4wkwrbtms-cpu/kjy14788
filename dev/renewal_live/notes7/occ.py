import json,sys,os,re
B='/home/claude/bw/orig'
def occ(num, books=range(1,40), limit=40):
    out=[]
    for b in books:
        d=f'{B}/{b:02d}'
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            c=int(f[:3]); vs=json.load(open(f'{d}/{f}'))
            for v,ws in vs.items():
                for w,lem,mo in ws:
                    if re.search(r'(^|/)'+num+r'( [a-z])?$', lem):
                        out.append((b,c,int(v),w,mo))
    out.sort()
    return out
# 쓰기: python3 notes7/occ.py H1234            → 구약 전체 횟수와 앞 25곳
#       python3 notes7/occ.py 1234:4           → 민수기(4권)만, 장별 횟수와 모든 곳
#       python3 notes7/occ.py 1234:4 --all     → 모든 곳을 다 보여 줌
ALL='--all' in sys.argv
for n in [a for a in sys.argv[1:] if not a.startswith('--')]:
    bk=range(1,40); one=False
    if ':' in n: n,bb=n.split(':'); bk=[int(x) for x in bb.split(',')]; one=True
    n=n.lstrip('Hh')
    if not one and not n.isdigit(): bk=range(40,67)   # 헬라어 기본형이면 신약에서 찾음
    o=occ(n,bk); print(n,len(o))
    import collections
    pc=collections.Counter((b,c) for b,c,v,w,m in o)
    print('  장별 횟수:',' '.join(f'{b}:{c}={k}' for (b,c),k in sorted(pc.items())))
    print('  ',[(b,c,v,w) for b,c,v,w,m in (o if (ALL or one) else o[:25])])
