import json,glob,os,re,html
L='/home/claude/lib/cm'
T=dict(zip("Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|I Samuel|II Samuel|I Kings|II Kings|I Chronicles|II Chronicles|Ezra|Nehemiah|Esther|Job|Psalms|Proverbs|Ecclesiastes|Song of Songs|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi".split('|'),"Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal".split()))
W={'Rashi':'rashi','Ramban':'ramban','Ibn Ezra':'ibn-ezra','Rashbam':'rashbam','Sforno':'sforno','Chizkuni':'chizkuni'}
def cl(t): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t))).strip()
def fl(x): return ' '.join(fl(y) for y in x) if isinstance(x,list) else (cl(x) if isinstance(x,str) else '')
tot={}
def put(w,o,T_):
    for c,ch in enumerate(T_,1):
        es=[{'c1':c,'v1':v,'c2':c,'v2':v,'text':t} for v,x in enumerate(ch or [],1) if (t:=fl(x).strip())]
        if es:
            os.makedirs(f'{L}/{w}/{o}',exist_ok=True); json.dump({'entries':es},open(f'{L}/{w}/{o}/{c}.json','w'),ensure_ascii=False); tot[w]=tot.get(w,0)+len(es)
            if o=='Num': tot[w+' 민']=tot.get(w+' 민',0)+len(es)
for f in glob.glob('/home/claude/ext/sef2/*.json'):
    d=json.load(open(f)); t=d['title']; x=d['text']
    if t=='Chizkuni':
        for k,y in x.items():
            if k in T: put('chizkuni',T[k],y.get('',y) if isinstance(y,dict) else y)
        continue
    a,b=t.split(' on ',1); put(W[a],T[b],x.get('',x) if isinstance(x,dict) else x)
print(tot)
