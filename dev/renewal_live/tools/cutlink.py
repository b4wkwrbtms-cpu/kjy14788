# 상관없는 연결 끊고 설명을 짧은 답으로 옮기기. python3 tools/cutlink.py 책 XID 목록.json   목록: [[장,절,카드id,제목,갈래], …]
import json,re,sys
B=int(sys.argv[1]); X=sys.argv[2]; N='/home/claude/renewal/notes7/nt'; BN=json.load(open('/home/claude/renewal/tools/book_names.json'))
ab={'창':1,'출':2,'레':3,'민':4,'신':5,'수':6,'삿':7,'룻':8,'삼상':9,'삼하':10,'왕상':11,'왕하':12,'대상':13,'대하':14,'시':19,'사':23,'렘':24,'겔':26,'히':58,'행':44,'롬':45}
J=lambda o:json.dumps(o,ensure_ascii=False)+'\n'
ul=open(f'{N}/unlink/{X}.jsonl','a'); nw=open(f'{N}/new/{X}.jsonl','a')
for c,v,i,t,k in json.load(open(sys.argv[3])):
    why=term=None
    for s in 'ac':
        p=f'{N}/new/ntv{B:02d}{c:03d}{s}.jsonl'; keep=[]
        for l in open(p):
            if not l.strip(): continue
            r=json.loads(l)
            if r['v']==v and r.get('link')==i: why,term=r['why'],r['term']
            else: keep.append(l)
        open(p,'w').writelines(keep)
    assert why,(c,v,i)
    o={B:[f'{c}:{v}']}
    for m in re.finditer(r'(?<![가-힣])('+'|'.join(sorted(ab,key=len,reverse=True))+r') (\d+:[\d–, ;:]*\d)',why):
        for z in re.split(r'[;,] ?(?=\d+:)',m[2]): b=ab[m[1]]; o.setdefault(b,[]); z in o[b] or o[b].append(z)
    ul.write(J(dict(b=B,c=c,v=v,id=i,why='이 절과 다른 이야기를 하는 카드(처음 읽는 사람 확인)')))
    nw.write(J(dict(b=B,c=c,v=v,term=term,card=dict(k=k,t=t,s=why,bl=[],src=[[', '.join(BN[b-1]+' '+', '.join(z) for b,z in o.items()),'']])))); print(c,v,term,o)
