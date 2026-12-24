import json,re,glob,sys
ALL={}
for f in glob.glob('/tmp/ovm/bible/nt/*.json'): ALL.update(json.load(open(f)))
R='/home/claude/renewal/notes7/nt'
cf=[];src={};add=[];miss=[]
def card_src(c):
    if c not in src: src[c]=[list(x) for x in ALL[c]['src']]
    return src[c]
for path in sys.argv[1:]:
    L=open(path).read().split('\n'); cid=None; i=0
    while i<len(L):
        m=re.match(r'#+ \d+\. (\S+)',L[i]) or re.match(r'#+ (n[nt]-\d\d-\S+)',L[i])
        if m: cid=m.group(1).strip('`')
        mo=re.match(r'\s*- old(?:\((출처 칸|소제목)\))?: (.*)',L[i])
        if mo and i+1<len(L) and re.match(r'\s*- new(?:\([^)]*\))?: ',L[i+1]):
            kind,o=mo.group(1),mo.group(2).strip()
            n=re.match(r'\s*- new(?:\([^)]*\))?: (.*)',L[i+1]).group(1).strip(); n='' if n=='""' else n
            o=o.strip('`'); n=n.strip('`')
            cd=ALL.get(cid)
            if not cd: miss.append((path,cid,'카드 없음')); i+=2; continue
            s=json.dumps(cd,ensure_ascii=False)
            if kind=='출처 칸' or any(o in x[0] for x in cd.get('src',[])) and not any(o in p for sec in cd['bl'] for it in sec.get('it',[]) for p in it.get('p',[])):
                sl=card_src(cid); hit=False
                for x in sl:
                    if o in x[0]: x[0]=x[0].replace(o,n); hit=True
                src[cid]=[x for x in sl if x[0].strip()]
                if not hit: miss.append((path,cid,'src',o[:40]))
            elif kind=='소제목':
                its=[it for sec in cd['bl'] for it in sec.get('it',[]) if it.get('h')==o]
                if not its: miss.append((path,cid,'h',o[:40]))
                else:
                    add.append({'id':cid,'h':o,'p':[],'mode':'drop'}); add.append({'id':cid,'h':n,'p':its[0]['p'],'mode':'append'})
            elif o in s:
                cf.append({'id':cid,'old':o,'new':n,'why':'마가 전수 검증 '+path.split('/')[-1]})
            else: miss.append((path,cid,'text',o[:50]))
            i+=2; continue
        i+=1
for m in miss: print('MISS',m)
print('cfix',len(cf),'src',len(src),'add',len(add))
if '--write' in sys.argv[0:1] or True:
    open('/tmp/apply_cf.jsonl','w').write(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in cf))
    open('/tmp/apply_src.jsonl','w').write(''.join(json.dumps({'id':k,'src':v},ensure_ascii=False)+'\n' for k,v in src.items()))
    open('/tmp/apply_add.jsonl','w').write(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in add))
