import json,glob,re,sys
O='/tmp/ovm/bible'
ALL={}
for f in glob.glob(f'{O}/nt/*.json'): ALL.update(json.load(open(f)))
for f in glob.glob(f'{O}/*.json'):
    pass
def paras(cd):
    for sec in cd.get('bl') or []:
        for it in sec.get('it') or []:
            for p in it.get('p') or []: yield sec.get('s'),it.get('h',''),p
args=sys.argv[1:]
for a in args:
    cid,kw=a.split('|',1)
    cd=ALL.get(cid)
    if not cd: print('없음',cid); continue
    for s,h,p in paras(cd):
        if re.search(kw,p): print(f'[{cid}] {s}/{h}: {p}\n')
    for x in cd.get('src') or []:
        if re.search(kw,str(x[0])): print(f'[{cid}] SRC {x}')
