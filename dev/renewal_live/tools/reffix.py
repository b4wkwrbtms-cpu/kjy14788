# 12-28 책 이름이 잘못 붙은 장:절 찾기(notes5/fixbare.py 가 앞 책 이름을 잘못 물려준 것). 그 문장 글과 두 책의 그 절을 맞대어 본다.
# python3 tools/reffix.py <빌드 bible> → /tmp/w_ref/cand.jsonl
import json,glob,re,sys,math,collections
B=sys.argv[1]
AB="창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계".split()
MZ=[json.load(open(f'{B}/mz/{b:02d}.json')) for b in range(1,67)]
def V(b,c,v):
    try: return MZ[b-1][c-1]['v'][v-1]
    except Exception: return ''
cl=lambda s:re.sub(r'[^가-힣 ]',' ',s)
def g(s):
    o=set()
    for w in cl(s).split():
        w=w[:4]
        if len(w)>=2: o|={w[k:k+2] for k in range(len(w)-1)}
    return o
df=collections.Counter(); N=0
for b in MZ:
    for c in b:
        for t in c['v']: N+=1; df.update(g(t))
W=lambda S:sum(math.log(N/(1+df[x])) for x in S)
ver=json.load(open('/home/claude/renewal/notes7/nt/verified.json'))
A={}
for f in glob.glob(f'{B}/nt/*.json'): A.update(json.load(open(f)))
pat=re.compile(r'(?<![가-힣])('+'|'.join(sorted(AB,key=len,reverse=True))+r') (\d+):(\d+)')
out=[]; tot=0
def texts(x,p=()):
    if isinstance(x,str): yield p,x
    elif isinstance(x,list):
        for k,y in enumerate(x): yield from texts(y,p+(k,))
    elif isinstance(x,dict):
        for k,y in x.items():
            if k!='src': yield from texts(y,p+(k,))
for i,c in A.items():
    m=re.match(r'(ot|nt)-(\d+)-0*(\d+)-',i)
    if not m: continue
    b,ch=int(m[2]),int(m[3])
    if str(ch) in ver.get(str(b),{}): continue
    for p,t in texts(c):
        ms=list(pat.finditer(t))
        for k,x in enumerate(ms):
            bb=AB.index(x[1])+1
            if bb==b: continue
            c1,v1=int(x[2]),int(x[3]); own=V(b,c1,v1)
            if not own: continue
            tot+=1; oth=V(bb,c1,v1)
            s=max(t.rfind('. ',0,x.start())+2 if t.rfind('. ',0,x.start())>=0 else 0, t.rfind('\n',0,x.start())+1)
            e=t.find('요. ',x.end()); e=len(t) if e<0 else e+2
            sen=t[s:e]; S=g(re.sub(r'\d+:\d+','',sen))
            fo,ft=W(S&g(own)),W(S&g(oth)) if oth else 0
            out.append(dict(id=i,path=p,at=x.start(),ref=x[0],b=b,ch=ch,same=c1==ch,own=round(fo,1),oth=round(ft,1),sen=sen,ov=own,tv=oth))
print('책이 다른 줄임 표기',tot)
json.dump(out,open('/tmp/w_ref/cand.json','w'),ensure_ascii=False)
C=collections.Counter()
for o in out:
    d=o['own']-o['oth']; C[('같은장' if o['same'] else '다른장', 'own큼' if d>12 else 'own조금' if d>4 else '비슷' if d>-4 else 'oth')]+=1
for k,v in sorted(C.items()): print(k,v)
