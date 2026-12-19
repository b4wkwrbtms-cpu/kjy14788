# 카드 속 ‘인용’(책 장:절)이 지금 앱 본문과 글자 그대로 맞는지 대조한다. 쓰기: python3 notes7/qchk.py <묶음 id>  (sw0076 작업자가 만든 것을 일반화)
import sys
import json,glob,re
R='/home/claude/renewal'
AB={'창':1,'출':2,'레':3,'민':4,'신':5,'수':6,'삿':7,'룻':8,'삼상':9,'삼하':10,'왕상':11,'왕하':12,'대상':13,'대하':14,'스':15,'느':16,'에':17,'욥':18,'시':19,'잠':20,'전':21,'아':22,'사':23,'렘':24,'애':25,'겔':26,'단':27,'호':28,'욜':29,'암':30,'옵':31,'욘':32,'미':33,'나':34,'합':35,'습':36,'학':37,'슥':38,'말':39,'마':40,'막':41,'눅':42,'요':43,'행':44,'롬':45,'고전':46,'고후':47,'갈':48,'엡':49,'빌':50,'골':51,'살전':52,'살후':53,'딤전':54,'딤후':55,'딛':56,'몬':57,'히':58,'약':59,'벧전':60,'벧후':61,'계':66,'요일':62,'요이':63,'요삼':64,'유':65}
AB.update({n:i+1 for i,n in enumerate(json.load(open(f'{R}/book_names.json')))})
pk=json.load(open(f'{R}/notes7/pk/{sys.argv[1]}.json'))
FILES=sorted(f for ch in pk['chapters'] for f in glob.glob(f"{R}/notes3/out/sw-{ch['b']:02d}-{ch['c']:03d}-*.json"))
cache={}
def vt(b,c,v):
    if b not in cache: cache[b]=json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
    try: return cache[b][c-1]['v'][v-1].replace('\n',' ')
    except Exception: return ''
def norm(s): return re.sub(r'\s+',' ',s)
for f in FILES:
    o=json.load(open(f))
    txt=json.dumps([o.get('core'),o.get('body'),o.get('deep'),o.get('alsow'),o.get('why')],ensure_ascii=False)
    for m in re.finditer(r'[‘“]([^’”‘“]{6,200})[’”]\s?\(([가-힣]{1,5}) (\d+):(\d+)(?:[–-](\d+))?',txt):
        q,bk,c,v,v2=m.groups()
        if bk not in AB: print(o['id'],'?book',bk); continue
        b=AB[bk]; c=int(c); v=int(v); v2=int(v2 or v)
        t=norm(' '.join(vt(b,c,x) for x in range(v,v2+1)))
        for seg in re.split(r'\s*…\s*',q):
            seg=norm(seg).strip(' .,?!')
            if len(seg)<4: continue
            sq=lambda z: re.sub(r'\s+','',re.sub(r'\([^)]{1,30}\)','',z))
            if seg not in t and sq(seg) not in sq(t) and re.sub(r'\s+','',seg) not in re.sub(r'\s+','',t): print(o['id'],f'{bk} {c}:{v}','NOT IN TEXT:',seg,'||',t[:120])
