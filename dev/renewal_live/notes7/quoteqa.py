import json,re,glob
B='/tmp/ovT/bible/'
n=json.load(open(B+'mz/42.json'))[0]['v']
nz=lambda s:re.sub(r'[\s“”‘’"\'.,!?…]|\([^()]*\)','',s); N=nz(''.join(n)); ALL=nz(''.join(v for f in glob.glob(B+'mz/*.json') for c in json.load(open(f)) for v in c['v']))
def strs(x,p=''):
    if isinstance(x,str): yield p,x
    elif isinstance(x,list):
        for i,y in enumerate(x): yield from strs(y,f'{p}/{i}')
    elif isinstance(x,dict):
        for k,y in x.items(): yield from strs(y,f'{p}/{k}')
seen=set()
for f in sorted(glob.glob(B+'nt/*.json')):
    for id_,c in json.load(open(f)).items():
        if id_ in seen: continue
        seen.add(id_)
        for p,s in strs(c):
            if not re.search(r'(눅|누가|누가복음) ?1[:장]',s) and not id_.startswith('nt-42-01'): continue
            for sen in re.split(r'(?<=[.!?])\s',s):
                if not (re.search(r'(눅|누가|누가복음) ?1[:장]|마리아|사가랴|엘리사벳|가브리엘|천사',sen)): continue
                bad=[q for q in re.findall(r'[‘“]([^‘’“”]{5,140})[’”]',sen) if len(nz(q))>=5 and nz(q) not in ALL]
                if bad: print(id_,p,'\n   ',sen,'\n    ✗',bad)
