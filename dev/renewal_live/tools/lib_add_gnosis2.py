# 반스·케임브리지(MyBible 꼴), 라시·람반·이븐 에즈라·라쉬밤(세파리아), 스펄전 설교, 켈러 설교 영어 원고를 서재에 넣는다
import sqlite3,json,re,os,html,collections,glob
X='/home/claude/ext'; L='/home/claude/lib/cm'
OSIS="Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev".split()
MB=[10,20,30,40,50,60,70,80,90,100,110,120,130,140,150,160,190,220,230,240,250,260,290,300,310,330,340,350,360,370,380,390,400,410,420,430,440,450,460,470,480,490,500,510,520,530,540,550,560,570,580,590,600,610,620,630,640,650,660,670,680,690,700,710,720,730]
N={n:o for n,o in zip(MB,OSIS)}
def cl(t): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t.replace('<p/>','\n')))).strip()
def put(w,o,c,es):
    os.makedirs(f'{L}/{w}/{o}',exist_ok=True); json.dump({'entries':es},open(f'{L}/{w}/{o}/{c}.json','w'),ensure_ascii=False)
for z,w in(('Barnes','barnes-ot'),('CBSC-c','cambridge')):
    q=sqlite3.connect(f'{X}/mb/{z}/.SQLite3'); D=collections.defaultdict(list)
    for b,c1,v1,c2,v2,t in q.execute('select book_number,chapter_number_from,verse_number_from,chapter_number_to,verse_number_to,text from commentaries order by 1,2,3'):
        o=N.get(b); 
        if not o or (w=='barnes-ot' and b>=470): continue
        c1,v1=int(c1 or 0),int(v1 or 0); c2=int(c2 or c1); v2=int(v2 or v1)
        if v1==0 and not v2: v2=0
        D[o,c1].append({'c1':c1,'v1':v1,'c2':c2,'v2':v2,'text':cl(t)})
    for (o,c),es in D.items(): put(w,o,c,es)
    print(w,len(D),'장',sum(map(len,D.values())),'글')
for k,w in(('Rashi','rashi'),('Ramban','ramban'),('Ibn Ezra','ibn-ezra'),('Rashbam','rashbam')):
    n=0
    for b,o in(('Genesis','Gen'),('Exodus','Exod'),('Leviticus','Lev'),('Numbers','Num'),('Deuteronomy','Deut')):
        f=f'{X}/Sefaria-Export/json/Commentary/Tanach/Torah/{b}/{k} on {b}/English/merged.json'
        if not os.path.exists(f): continue
        T=json.load(open(f))['text']; T=T.get('',T) if isinstance(T,dict) else T
        m=0
        for c,ch in enumerate(T,1):
            es=[]
            for v,x in enumerate(ch,1):
                t=' '.join(cl(y) for y in (x if isinstance(x,list) else [x]) if y)
                if t: es.append({'c1':c,'v1':v,'c2':c,'v2':v,'text':t}); m+=1
            if es: put(w,o,c,es)
        print(w,o,m,'절'); n+=m
# 스펄전 설교: 본문 구절로 찾기
EN=dict(zip("Genesis Exodus Leviticus Numbers Deuteronomy Joshua Judges Ruth|1 Samuel|2 Samuel|1 Kings|2 Kings|1 Chronicles|2 Chronicles|Ezra|Nehemiah|Esther|Job|Psalm|Proverbs|Ecclesiastes|Song of Solomon|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|Mark|Luke|John|Acts|Romans|1 Corinthians|2 Corinthians|Galatians|Ephesians|Philippians|Colossians|1 Thessalonians|2 Thessalonians|1 Timothy|2 Timothy|Titus|Philemon|Hebrews|James|1 Peter|2 Peter|1 John|2 John|3 John|Jude|Revelation".replace('Genesis Exodus Leviticus Numbers Deuteronomy Joshua Judges Ruth','Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth').split('|'),OSIS))
EN['Psalms']='Ps'; rx=re.compile(r'\b('+'|'.join(sorted(map(re.escape,EN),key=len,reverse=True))+r')\s+(\d+):(\d+)(?:\s*[-–]\s*(\d+))?')
D=collections.defaultdict(list); n=0; miss=0
for f in sorted(glob.glob(f'{X}/chspurgeon-sermons/volume-*/sermon*.md')):
    s=open(f).read(); h=re.search(r'^# (.+)$',s,re.M); head=s[:s.find('\n\n',s.find('\n> ')+3)+1] if '\n> ' in s else s[:900]
    m=rx.findall(head.split('---',2)[-1]) or rx.findall(head)
    if not m or not h: miss+=1; continue
    n+=1; body=s[h.start():]
    for bk,c,v,e in dict.fromkeys(m):
        D[EN[bk],int(c)].append({'c1':int(c),'v1':int(v),'c2':int(c),'v2':int(e or v),'text':body})
for (o,c),es in D.items(): put('spurgeon',o,c,es)
print('스펄전 설교',n,'구절 못 찾음',miss)
