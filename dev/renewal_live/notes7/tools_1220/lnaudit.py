import json,glob,re,unicodedata,collections,sys,ast
O='/tmp/ovm/bible'
ALL={}
for f in glob.glob(f'{O}/nt/*.json'): ALL.update(json.load(open(f)))
def norm(w):
    w=unicodedata.normalize('NFD',w); return ''.join(c for c in w if not unicodedata.combining(c)).lower().replace('ς','σ')
GRK=re.compile(r'[Ͱ-Ͽἀ-῿]+')
def orig(b,c):
    try: return json.load(open(f'/home/claude/bw/orig/{b}/{c:03d}.json'))
    except: return {}
BN=json.load(open('book_names.json'))
def parse_l(l):
    m=re.match(r'(.+?)\s*(\d+):(\d+)',l or '')
    if not m: return None
    nm=m.group(1).strip()
    return (BN.index(nm)+1 if nm in BN else None,int(m.group(2)),int(m.group(3)))
res=collections.Counter(); bad=[]
for b in map(int,sys.argv[1].split(',')):
    x=json.load(open(f'{O}/x/{b:02d}.json')); mz=json.load(open(f'{O}/mz/{b:02d}.json'))
    for c,xc in x.items():
        for v,ls in (xc.get('ln') or {}).items():
            t=mz[int(c)-1]['v'][int(v)-1]; tt=re.sub(r'\([^()]*\)','',t)
            for e in ls:
                res['링크']+=1; cid=e[0]; cd=ALL.get(cid)
                if not cd: bad.append(('카드 없음',b,c,v,cid)); continue
                term=e[1] if len(e)>1 else ''
                if term and term not in t and term not in tt: bad.append(('밑줄 낱말이 절에 없음',b,c,v,cid,term)); continue
                L=parse_l(cd.get('l'))
                if L and L==(b,int(c),int(v)): res['자기 절']+=1; continue
                # 다른 절 카드: 원어 낱말 겹침
                tm=cd.get('tm') or []
                if isinstance(tm,str):
                    try: tm=ast.literal_eval(tm)
                    except: tm=[]
                g=[norm(w) for row in tm for w in GRK.findall(row[0] if row else '')]
                if not g: res['원어 없는 카드(다른 절)']+=1; continue
                ws=set()
                o=orig(b,int(c))
                for vv in (int(v)-1,int(v),int(v)+1):
                    for w in o.get(str(vv),[]): ws.add(norm(w[0]).strip('.,;·’')); ws.add(norm(w[1]))
                hit=any(any(gw[:5]==w[:5] for w in ws if len(w)>=3) for gw in g if len(gw)>=3)
                if hit: res['다른 절·원어 겹침']+=1
                else: bad.append(('원어 겹침 없음',b,c,v,cid,term,cd.get('l'),cd.get('t')[:30]))
print(res)
cnt=collections.Counter(x[0] for x in bad); print(cnt)
for x in bad: print(x)
