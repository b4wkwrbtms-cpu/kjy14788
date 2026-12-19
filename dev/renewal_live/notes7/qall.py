import json,glob,re,sys
O=sys.argv[1]; TARGET=set(map(int,sys.argv[2].split(',')))
N=json.load(open('/home/claude/renewal/book_names.json'))
AB={'마':40,'막':41,'눅':42,'요':43,'행':44,'롬':45,'고전':46,'고후':47,'갈':48,'엡':49,'빌':50,'골':51,'살전':52,'살후':53,'딤전':54,'딤후':55,'딛':56,'몬':57,'히':58,'약':59,'벧전':60,'벧후':61,'요일':62,'요이':63,'요삼':64,'유':65,'계':66}
AB.update({n:i+1 for i,n in enumerate(N)})
MZ={}
def vt(b,c,v):
    if b not in MZ: MZ[b]=json.load(open(f'{O}/mz/{b:02d}.json'))
    try: return MZ[b][c-1]['v'][v-1]
    except Exception: return None
sq=lambda z: re.sub(r'[\s·,.?!‘’“”]+','',re.sub(r'\([^)]{1,40}\)','',z))
seen=set(); bad=[]
for f in sorted(glob.glob(f'{O}/nt/*.json')):
    fb=int(f[-7:-5])
    for k,c in json.load(open(f)).items():
        if k in seen: continue
        seen.add(k)
        m0=re.match(r'[a-z]+-(\d\d)-',k); cb=int(m0.group(1)) if m0 else fb
        paras=[c.get('s') or '']+[p for bl in c.get('bl') or [] for it in bl.get('it') or [] for p in it.get('p') or []]
        for p in paras:
            for m in re.finditer(r'[‘“]([^’”‘“]{6,200})[’”]\s?\((?:([가-힣]{1,5}) )?(\d+):(\d+)(?:[–-](\d+))?\)',p):
                q,bk,ch,v,v2=m.groups()
                if '개역' in p[max(0,m.start()-14):m.start()]: continue
                b=AB.get(bk) if bk else cb
                if b not in TARGET: continue
                tx=' '.join(filter(None,(vt(b,int(ch),x) for x in range(int(v),int(v2 or v)+1))))
                if not tx: continue
                for seg in re.split(r'\s*…\s*',q):
                    seg=seg.strip()
                    if len(sq(seg))>=4 and sq(seg) not in sq(tx):
                        bad.append((k,f'{bk or N[b-1]} {ch}:{v}',seg[:50],tx.replace(chr(10),' ')[:80])); break
print(len(bad))
json.dump(bad,open('/tmp/qbad.json','w'),ensure_ascii=False,indent=0)
for x in bad[:25]: print(x)
