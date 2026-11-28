import json,glob,re
R='/home/claude/renewal'
isHan=lambda ch: bool(ch) and '가'<=ch<='힣'
src=open(R+'/tools/mkapp.py').read()
m=re.search(r'^PART2 = \[.*?\]\s*$',src,re.S|re.M); exec(m.group(0))
def ft(text,term):
    i=text.find(term)
    while i>=0:
        j=i+len(term);before=text[i-1] if i>0 else '';rest=text[j:j+3]
        if not isHan(before) and (not isHan(text[j:j+1]) or any(rest.startswith(p) for p in PART2)): return i
        i=text.find(term,j)
    return -1
MZ={};bad=[]
for d in ('notes3/out','notes2/out'):
  for f in glob.glob(f'{R}/{d}/*.json'):
    try: cd=json.load(open(f))
    except: continue
    if not isinstance(cd,dict) or 'term' not in cd or not isinstance(cd.get('v'),int): continue
    b=cd['b']
    if b not in MZ: MZ[b]=json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
    try: t=MZ[b][cd['c']-1]['v'][cd['v']-1]
    except: continue
    if ft(t,cd['term'])<0: bad.append((f,b,cd['c'],cd['v'],cd['term'],t.replace('\n',' ')[:170]))
json.dump(bad,open('/tmp/term_bad.json','w'),ensure_ascii=False)
for x in bad: print(x[0].split('/')[-1],x[1],x[2],x[3],'|',x[4],'|',x[5])
print('어긋난 카드',len(bad))
