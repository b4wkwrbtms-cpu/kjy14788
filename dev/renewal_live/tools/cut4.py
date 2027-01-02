# 민수기 총괄 정리: 끊기(move: 설명을 짧은 답으로 / drop: 같은 밑줄에 더 맞는 카드가 있어 그냥 뗌 / relink: 다른 카드로)
# python3 tools/cut4.py 목록.json XID   목록 [[장,절,옛id,밑줄,꼴,제목 또는 새id], …]  설명 글은 시험 빌드(/tmp/ovT)에서 가져옴
import json,re,sys,os
N='/home/claude/renewal/notes7/nt';X=sys.argv[2];BN=json.load(open('/home/claude/renewal/tools/book_names.json'))
ab={'창':1,'출':2,'레':3,'민':4,'신':5,'수':6,'삿':7,'룻':8,'삼상':9,'삼하':10,'왕상':11,'왕하':12,'대상':13,'대하':14,'스':15,'느':16,'에':17,'욥':18,'시':19,'잠':20,'전':21,'아':22,'사':23,'렘':24,'애':25,'겔':26,'단':27,'호':28,'욜':29,'암':30,'옵':31,'욘':32,'미':33,'나':34,'합':35,'습':36,'학':37,'슥':38,'말':39,'마':40,'막':41,'눅':42,'요':43,'행':44,'롬':45,'고전':46,'고후':47,'갈':48,'엡':49,'빌':50,'골':51,'히':58,'약':59,'벧전':60,'벧후':61,'요일':62,'유':65,'계':66}
x=json.load(open('/tmp/ovT/bible/x/04.json'));J=lambda o:json.dumps(o,ensure_ascii=False)+'\n'
ul=[];nw=[]
for c,v,i,term,md,a in json.load(open(sys.argv[1])):
    L=[l for l in x[str(c)]['ln'].get(str(v),[]) if l[0]==i and l[1]==term]; assert len(L)==1,(c,v,i,term,L)
    why=L[0][3];k=L[0][2]
    for s in 'ac':
        p=f'{N}/new/ntv04{c:03d}{s}.jsonl'
        if not os.path.exists(p):continue
        R=[json.loads(l) for l in open(p) if l.strip()]
        K=[r for r in R if not(r['v']==v and r.get('link')==i and (r['term']==term or term in r['term'] or r['term'] in term))]
        if len(K)!=len(R): open(p,'w').writelines(J(r) for r in K)
    same=[l for l in x[str(c)]['ln'][str(v)] if l[0]==i and l[1]!=term]
    if not same: ul.append(dict(b=4,c=c,v=v,id=i,why='누른 말과 다른 이야기를 하는 카드(처음 읽는 사람 확인)'))
    if md=='relink': nw.append(dict(b=4,c=c,v=v,term=term,link=a,why=why))
    if md=='move':
        o={4:[f'{c}:{v}']}
        for m in re.finditer(r'(?<![가-힣])('+'|'.join(sorted(list(ab)+[BN[b-1] for b in ab.values()],key=len,reverse=True))+r') (\d+:[\d–, ;:]*\d)',why):
            b=ab.get(m[1]) or BN.index(m[1])+1
            for z in re.split(r'[;,] ?(?=\d+:)',m[2]): o.setdefault(b,[]); z in o[b] or o[b].append(z)
        nw.append(dict(b=4,c=c,v=v,term=term,card=dict(k=k,t=a,s=why,bl=[],src=[[', '.join(BN[b-1]+' '+', '.join(z) for b,z in sorted(o.items())),'']])))
    if same: print('같은 카드가 이 절에 또 걸림',c,v,i,[l[1] for l in same])
open(f'{N}/unlink/{X}.jsonl','a').writelines(map(J,ul));open(f'{N}/new/{X}.jsonl','a').writelines(map(J,nw));print(len(ul),len(nw))
