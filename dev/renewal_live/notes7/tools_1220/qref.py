import json,glob,re,sys
O=sys.argv[1] if len(sys.argv)>1 else '/tmp/ovm/bible'
ALL={}
for f in glob.glob(f'{O}/nt/*.json'): ALL.update(json.load(open(f)))
BN=json.load(open('/home/claude/renewal/book_names.json'))
AB={'마':40,'막':41,'눅':42,'요':43,'행':44,'롬':45,'고전':46,'고후':47,'창':1,'출':2,'레':3,'민':4,'신':5,'사':23,'렘':24,'시':19,'단':27,'슥':38,'말':39,'호':28,'히':58}
AB.update({n:i+1 for i,n in enumerate(BN)})
MZ={}
def vt(b,c,v):
    if b not in MZ:
        try: MZ[b]=json.load(open(f'{O}/mz/{b:02d}.json'))
        except: MZ[b]=None
    try: return MZ[b][c-1]['v'][v-1]
    except: return None
N=lambda s: re.sub(r'[\s\.,!?“”‘’\'"·…—–\-:;]','',re.sub(r'\([^()]*\)','',s))
Q=re.compile(r'‘([^’]{2,40})’\s*\(([^()]{3,60})\)')
REF=re.compile(r'(?:([가-힣]+)\s*)?(\d+):(\d+)(?:[–-](\d+))?')
out=[]
for cid,cd in ALL.items():
    if not cid.startswith(sys.argv[2] if len(sys.argv)>2 else ('nt-41','nn-41')): continue
    mb=re.match(r'n[tn]-(\d\d)',cid); defb=int(mb.group(1))
    s=json.dumps(cd.get('bl'),ensure_ascii=False)+json.dumps(cd.get('s',''),ensure_ascii=False)
    for m in Q.finditer(s):
        ph,refs=m.group(1),m.group(2)
        if re.search(r'[Ͱ-Ͽἀ-῿א-ת]',refs) or re.search(r'[Ͱ-Ͽἀ-῿]',ph): continue
        b=defb; rs=[]
        for r in re.split(r'[;,]',refs):
            mm=REF.search(r)
            if not mm: continue
            if mm.group(1):
                if mm.group(1) in AB: b=AB[mm.group(1)]
                else: continue
            rs.append((b,int(mm.group(2)),int(mm.group(3)),int(mm.group(4) or mm.group(3))))
        if len(rs)<1: continue
        p=N(ph); core=p[:-2] if len(p)>5 else p[:-1] if len(p)>3 else p
        for b_,c,v1,v2 in rs:
            txt=''.join(vt(b_,c,v) or '' for v in range(v1,v2+1))
            if not txt: continue
            if core not in N(txt): out.append((cid,ph,refs,(b_,c,v1)))
for o in out: print(o)
print(len(out))
