#!/usr/bin/env python3
# 서가 앱의 ‘주석 원문’ 자료 만들기 (2027-01-02, 사용자 “아니야 통으로 올려”)
# 공개 저작물과, 공개를 허락한 판(CC)만. 켈러 영어 원고·IVP·카리스는 넣지 않는다.
# 낼 곳: <out>/v/BB/CCC.gz (절마다 주석 묶음) , <out>/l/BB/CCC-작품.gz (긴 글) , <out>/works.json
import json,os,re,html,gzip,sys,glob,collections,sqlite3
sys.path.insert(0,'/home/claude/renewal/notes7')
import seojae
L='/home/claude/lib/cm'; OS_=seojae.OSIS; OUT=sys.argv[1]; APP='/home/claude/kjy14788/bible'; EXT='/home/claude/ext'
# 작품: id, 이름, 소개, 갈래(w 서양 주석, j 유대 주석, s 설교·강해), 이용 허락, 합칠 폴더들
W=[('matthew-henry','매튜 헨리','17–18세기 영국 목사','w','공개 저작물',['matthew-henry']),
('john-calvin','칼뱅','16세기 종교개혁자','w','공개 저작물',['john-calvin','calvin2']),
('john-gill','존 길','18세기 영국 침례교 목사','w','공개 저작물',['john-gill','gill2']),
('keil-delitzsch','카일·델리취','19세기 독일 구약학자들','w','공개 저작물',['keil-delitzsch','kd2']),
('jfb','제이미슨·포셋·브라운','19세기 영국 목사 세 사람','w','공개 저작물',['jamieson-fausset-brown','jfb2']),
('adam-clarke','애덤 클라크','18–19세기 영국 감리교 신학자','w','공개 저작물',['adam-clarke','clarke2']),
('wesley','존 웨슬리','18세기 감리교 창시자','w','공개 저작물',['wesley']),
('ellicott','엘리콧 주석','19세기 영국 주교가 엮은 주석','w','공개 저작물',['ellicott']),
('benson','조지프 벤슨','18–19세기 영국 감리교 목사','w','공개 저작물',['benson']),
('pulpit','풀핏 주석','19세기 영국 설교자용 주석','w','공개 저작물',['pulpit']),
('poole','매튜 풀','17세기 영국 청교도 목사','w','공개 저작물',['poole']),
('barnes','반스 주해','19세기 미국 목사 반스의 이름으로 묶인 주해(구약은 여러 영국 학자가 나누어 씀)','w','공개 저작물',['barnes','barnes-ot']),
('cambridge','케임브리지 주석','19세기 말–20세기 초 영국 학자들','w','공개 저작물',['cambridge']),
('meyer','마이어','19세기 독일 신약학자','w','공개 저작물',['meyer']),
('bengel','벵엘','18세기 독일 신학자','w','공개 저작물',['bengel']),
('vincent','빈센트','19세기 미국 학자의 신약 낱말 연구','w','공개 저작물',['vincent']),
('burkitt','윌리엄 버킷','17세기 영국 목사','w','공개 저작물',['burkitt']),
('lightfoot','존 라이트풋','17세기 히브리 문헌 학자','w','공개 저작물',['lightfoot']),
('geneva','제네바 성경 주','16세기 영어 성경의 난외주','w','공개 저작물',['geneva']),
('haydock','헤이독','19세기 영국 가톨릭 사제','w','공개 저작물',['haydock']),
('bullinger','불링거','20세기 초 컴패니언 성경 주','w','공개 저작물',['bullinger']),
('scofield','스코필드','1917년 관주 성경의 주','w','공개 저작물',['scofield']),
('dtn','다비 번역 주','19세기 존 넬슨 다비','w','공개 저작물',['dtn']),
('pnt','민중 신약 주해','19세기 미국 목사 B. W. 존슨','w','공개 저작물',['pnt']),
('tfg','사복음서 대조 주해','맥가비·펜들턴, 1914','w','공개 저작물',['tfg']),
('abbott','그림 신약','19세기 미국 애벗 형제','w','공개 저작물',['abbott']),
('tyndale','틴데일 스터디 노트','틴데일 하우스 출판사의 현대 노트','w','CC BY-SA 4.0 · Tyndale House Publishers',['tyndale','tyndale2']),
('rashi','라시','11세기 프랑스 유대 주석가','j','',None),('ibn-ezra','이븐 에즈라','12세기 스페인 유대 주석가','j','',None),('rashbam','라쉬밤','12세기, 라시의 외손자','j','',None),
('ramban','람반(나흐마니데스)','13세기 스페인 유대 주석가','j','',None),('chizkuni','히즈쿠니','13세기 프랑스 유대 주석가','j','',None),('sforno','스포르노','16세기 이탈리아 유대 주석가','j','',None),
('chrysostom','크리소스톰','4세기 교부의 설교','s','공개 저작물',['chrysostom']),('augustine','아우구스티누스','4–5세기 교부의 강해','s','공개 저작물',['augustine']),
('catena','황금 사슬','13세기 아퀴나스가 모은 교부들의 풀이','s','공개 저작물',['catena']),('luther','루터','16세기 종교개혁자','s','공개 저작물',['luther']),
('expositor','엑스포지터스 바이블','19세기 말 설교자들의 강해','s','공개 저작물',['expositor']),('maclaren','알렉산더 매클래런','19세기 영국 설교자','s','공개 저작물',['maclaren']),
('tod','스펄전 『다윗의 보고』','스펄전의 시편 강해','s','공개 저작물',['tod']),('spurgeon','스펄전 설교','이 말씀을 본문으로 한 설교','s','공개 저작물(CC0 판)',['spurgeon'])]
LONG={'chrysostom','augustine','catena','luther','expositor','maclaren','tod','spurgeon'}
def tidy(t): return re.sub(r'\n{3,}','\n\n',re.sub(r'[ \t]+\n','\n',re.sub(r'[ \t]{2,}',' ',t))).strip()
def ent(w,dirs):
    """(책 번호 0부터, 장) → [[v1,c2,v2,제목,글]]"""
    R={}
    for d in dirs:
        for p in glob.glob(f'{L}/{d}/*/*.json'):
            o,c=p.split('/')[-2],p.split('/')[-1][:-5]
            if o not in OS_ or not c.isdigit(): continue
            j=json.load(open(p)); es=[]
            if j.get('intro') and str(j['intro'])!='None' and len(str(j['intro']))>20: es.append([0,int(c),0,'장 머리말',tidy(str(j['intro']))])
            for e in j['entries']:
                t=tidy(e.get('text') or '')
                if t: es.append([int(e['v1'] or 0),int(e.get('c2') or e['c1']),int(e.get('v2') or e['v1'] or 0),(e.get('title') or '') if str(e.get('title'))!='None' else '',t])
            k=(OS_.index(o),int(c))
            if k not in R or sum(len(x[4]) for x in es)>sum(len(x[4]) for x in R[k]): R[k]=es
    return R
# ---- 반스 구약·케임브리지는 문단을 살려 원본에서 다시
def mybible(z,old):
    q=sqlite3.connect(f'{EXT}/mb/{z}/.SQLite3'); MB=[10,20,30,40,50,60,70,80,90,100,110,120,130,140,150,160,190,220,230,240,250,260,290,300,310,330,340,350,360,370,380,390,400,410,420,430,440,450,460,470,480,490,500,510,520,530,540,550,560,570,580,590,600,610,620,630,640,650,660,670,680,690,700,710,720,730]
    R=collections.defaultdict(list)
    for b,c1,v1,c2,v2,t in q.execute('select book_number,chapter_number_from,verse_number_from,chapter_number_to,verse_number_to,text from commentaries order by 1,2,3'):
        if b not in MB: continue
        b=MB.index(b)
        if old and b>=39: continue
        t=re.sub(r'\s*\n\s*',' ',t); t=re.sub(r'<(?:/p|p/|br ?/?|/li|/h\d|p(?: [^>]*)?)>','\n\n',t,flags=re.I); t=tidy(re.sub(r'\n +','\n',html.unescape(re.sub(r'<[^>]+>','',t))))
        c1,v1=int(c1 or 0),int(v1 or 0)
        if t: R[b,c1].append([v1,int(c2 or c1),int(v2 or v1),'',t])
    return R
# ---- 유대 주석: 공개를 허락한 판만, 히브리어 절 번호를 우리 번호로
T=seojae and dict(zip("Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|I Samuel|II Samuel|I Kings|II Kings|I Chronicles|II Chronicles|Ezra|Nehemiah|Esther|Job|Psalms|Proverbs|Ecclesiastes|Song of Songs|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi".split('|'),range(39)))
# 히브리어 성경 절 → 우리(개역·영어) 절
def rng(c,a,b,ec,ev): return {(c,v):(ec,ev+v-a) for v in range(a,b+1)}
HX={0:[(32,1,1,31,55),(32,2,40,32,1)],1:[(7,26,29,8,1),(8,1,40,8,5),(21,37,37,22,1),(22,1,40,22,2)],2:[(5,20,26,6,1),(6,1,40,6,8)],3:[(17,1,15,16,36),(17,16,40,17,1),(25,19,19,26,1),(30,1,1,29,40),(30,2,40,30,1)],
4:[(13,1,1,12,32),(13,2,40,13,1),(23,1,1,22,30),(23,2,40,23,1),(28,69,69,29,1),(29,1,40,29,2)],8:[(21,1,1,20,42),(21,2,40,21,1),(24,1,1,23,29),(24,2,40,24,1)],9:[(19,1,1,18,33),(19,2,60,19,1)],10:[(5,1,14,4,21),(5,15,40,5,1),(22,44,60,22,43)],11:[(12,1,1,11,21),(12,2,40,12,1)],
12:[(5,27,41,6,1),(6,1,90,6,16),(12,5,60,12,4)],13:[(1,18,18,2,1),(2,1,40,2,2),(13,23,23,14,1),(14,1,40,14,2)],15:[(3,33,38,4,1),(4,1,40,4,7),(10,1,1,9,38),(10,2,60,10,1)],17:[(40,25,32,41,1),(41,1,40,41,9)],20:[(4,17,17,5,1),(5,1,40,5,2)],21:[(7,1,1,6,13),(7,2,40,7,1)],
22:[(8,23,23,9,1),(9,1,40,9,2),(64,1,40,64,2)],23:[(8,23,23,9,1),(9,1,40,9,2)],25:[(21,1,5,20,45),(21,6,60,21,1)],26:[(3,31,33,4,1),(4,1,60,4,4),(6,1,1,5,31),(6,2,60,6,1)],27:[(2,1,2,1,10),(2,3,40,2,1),(12,1,1,11,12),(12,2,40,12,1),(14,1,1,13,16),(14,2,40,14,1)],
28:[(3,1,5,2,28),(4,1,40,3,1)],31:[(2,1,1,1,17),(2,2,40,2,1)],32:[(4,14,14,5,1),(5,1,40,5,2)],33:[(2,1,1,1,15),(2,2,40,2,1)],37:[(2,1,4,1,18),(2,5,40,2,1)],38:[(3,19,24,4,1)]}
P2={51,52,54,60}; P1=set()
for x in '3-9 12-13 18-22 30-31 34 36 38-42 44-49 53 55-59 61-65 67-70 75-77 80-81 83-85 88-89 92 102 108 140 142'.split():
    a_,_,b_=x.partition('-'); P1|=set(range(int(a_),int(b_ or a_)+1))
HM=[]
for b in range(39):
    m={}
    for r in HX.get(b,[]): m.update(rng(*r))
    if b==18: m={(c,v):(c,max(0,v-(2 if c in P2 else 1))) for c in P1|P2 for v in range(1,120)}
    HM.append((m,True))
PREF=['Public Domain','CC-BY','CC0','CC-BY-SA','CC-BY-NC']
NICE=[('Rosenbaum','로젠바움·질버만 영역(1929–1934), 공개 저작물'),('Friedl','프리들랜더 영역(1873), 공개 저작물'),('Chavel','C. B. Chavel 영역, Shilo, CC BY'),('Strickman','Strickman·Silver 영역, Menorah, CC BY-NC'),('Shachter','J. F. Shachter 영역, CC BY'),('Munk','Eliyahu Munk 영역, CC BY'),('Soncino','Soncino 영역, CC BY'),('Metsudah','Metsudah 영역, CC BY'),('Feuer','Mike Feuer 영역, CC BY'),('Sefaria','Sefaria 공동 번역, CC0'),('Wikisource','Wikisource, CC BY-SA')]
def jew():
    R=collections.defaultdict(lambda:collections.defaultdict(list)); C=collections.defaultdict(dict); src=collections.Counter()
    F=[]
    for l in open(f'{EXT}/sef3/list.txt'):
        i,f=l.rstrip('\n').split('|',1)
        try: d=json.load(open(f'{EXT}/sef3/{i}.json'))
        except Exception: continue
        lic=str(d.get('license'))
        if lic not in PREF: continue
        F.append((PREF.index(lic),d))
    def size(x): return sum(map(size,x)) if isinstance(x,list) else (sum(map(size,x.values())) if isinstance(x,dict) else len(x or ''))
    F.sort(key=lambda p:(p[0],-size(p[1]['text'])))
    def cl(t): return re.sub(r'[ \t]+',' ',html.unescape(re.sub(r'<[^>]+>','',re.sub(r'<br ?/?>','\n',re.sub(r'<sup[^>]*>.*?</sup>\s*(<i class="footnote">.*?</i>(?=\s|$|[.,;:A-Z]))?','',t,flags=re.S))))).strip()
    def fl(x): return '\n\n'.join(y for y in (fl(z) for z in x) if y) if isinstance(x,list) else (cl(x) if isinstance(x,str) else '')
    for _,d in F:
        t=d['title']; vt=d.get('versionTitle',''); nice=next((n for k,n in NICE if k in vt),None)
        if not nice: continue
        if t=='Chizkuni': parts=[('chizkuni',k,y) for k,y in d['text'].items()]
        else: a,bk=t.split(' on ',1); parts=[(a.lower().replace(' ','-'),bk,d['text'])]
        for w,bk,x in parts:
            if bk not in T: continue
            b=T[bk]; x=x.get('',x) if isinstance(x,dict) else x
            if not isinstance(x,list): continue
            for c,ch in enumerate(x,1):
                for v,y in enumerate(ch or [],1):
                    s=fl(y)
                    if not s or (b,c,v) in C[w]: continue
                    C[w][b,c,v]=1; ec,ev=HM[b][0].get((c,v),(c,v)); R[w][b,ec].append([ev,ec,ev,'',s,nice]); src[w,nice]+=1
    for w in R:
        for k in R[w]: R[w][k].sort(key=lambda e:e[0])
    return R,src
def dump(p,o):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'wb') as f: f.write(gzip.compress(json.dumps(o,ensure_ascii=False,separators=(',',':')).encode(),9,mtime=0))
if __name__=='__main__':
    print('히브리어 절 번호가 딱 맞게 이어지지 않은 책(구간으로 맞춤):',[OS_[b] for b in range(39) if not HM[b][1]])
    V=collections.defaultdict(dict); LG=collections.defaultdict(dict); J,src=jew(); st={}
    for w,nm,who,g,lic,dirs in W:
        if dirs is None: R=J.get(w,{})
        else:
            R=ent(w,[d for d in dirs if d not in('barnes-ot','cambridge')])
            if w=='barnes': R={**{k:v for k,v in R.items() if k[0]>=39},**mybible('Barnes',True)}
            if w=='cambridge': R=mybible('CBSC-c',False)
            if w=='cambridge':   # 모듈에서 빠진 장을 Bible Hub 로 채운 서재 글(2027-01-02, 민 10–13장)
                for k,es in ent(w,['cambridge']).items():
                    if sum(len(x[4]) for x in es)>1.5*sum(len(x[4]) for x in R.get(k,[])): R[k]=es
        for (b,c),es in R.items():
            if c<1 or c>len(json.loads('0') if False else range(200)): continue
            es=sorted(es,key=lambda e:(e[0],e[2]))
            if w in LONG: LG[b,c][w]=es
            else: V[b,c][w]=es
        st[w]=(len(R),sum(len(e[4]) for es in R.values() for e in es))
        print(w,'장',st[w][0],'글자',st[w][1])
    BIBN=[len(json.load(open(f'{APP}/mz/{b+1:02d}.json'))) if b<39 or os.path.exists(f'{APP}/mz/{b+1:02d}.json') else 0 for b in range(66)]
    n=0
    for b in range(66):
        for c in range(1,BIBN[b]+1):
            o={'w':V.get((b,c),{}),'l':{}}
            for w,es in LG.get((b,c),{}).items():
                dump(f'{OUT}/l/{b+1:02d}/{c:03d}-{w}.gz',es)
                def ttl(e):
                    if e[3]: return e[3][:120]
                    m=re.match(r'#\s*(.+)',e[4]); return (m[1] if m else re.sub(r'\s+',' ',e[4][:90]))[:120]
                o['l'][w]=[[e[0],e[1],e[2],ttl(e),len(e[4])] for e in es]
            if o['w'] or o['l']: dump(f'{OUT}/v/{b+1:02d}/{c:03d}.gz',o); n+=1
    json.dump({'works':[[w,nm,who,g,lic] for w,nm,who,g,lic,_ in W if st[w][0]]},open(f'{OUT}/works.json','w'),ensure_ascii=False)
    print('장 묶음',n); print({f'{a} {b}':k for (a,b),k in src.items()})
