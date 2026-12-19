# IVP 성경신학사전 쪽별 글에서 성경 장:절 언급을 모아 책별 절→쪽 지도를 만든다(비공개 폴더에만 저장).
import re,glob,json,os,collections
AB="창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계".split()
num={a:i+1 for i,a in enumerate(AB)}
for o,r in {'녹':'눅','엠':'엡','용':'욥','롬':'롬'}.items(): num[o]=num[r]
alt=sorted(num,key=len,reverse=True)
bk=re.compile(r'(?<![가-힣])('+'|'.join(alt)+r')\s*(\d{1,3})\s*[:：]\s*(\d{1,3})')
cont=re.compile(r'^\s*[,;]\s*(?:(\d{1,3})\s*[:：]\s*)?(\d{1,3})')
D=collections.defaultdict(lambda:collections.defaultdict(set))
base='/home/claude/private/ivp/pages'
for f in sorted(glob.glob(base+'/*.txt')):
    p=int(os.path.basename(f)[:4]); t=open(f,encoding='utf-8',errors='ignore').read()
    t=re.sub(r'\s+',' ',t)
    for m in bk.finditer(t):
        b=num[m.group(1)]; c=int(m.group(2)); v=int(m.group(3))
        D[b][f'{c}:{v}'].add(p)
        rest=t[m.end():m.end()+120]
        while True:
            n=cont.match(rest)
            if not n: break
            if n.group(1): c=int(n.group(1))
            v=int(n.group(2)); D[b][f'{c}:{v}'].add(p); rest=rest[n.end():]
            rest=re.sub(r'^\s*-\s*\d+','',rest)
out={b:{k:sorted(s) for k,s in vs.items()} for b,vs in D.items()}
json.dump(out,open('/home/claude/private/ivp/verse_pages.json','w'),ensure_ascii=False)
for b in (40,41,42,43): print(b,len(out.get(b,{})),sum(len(x) for x in out.get(b,{}).values()))
print('5:3',out[40].get('5:3'),'9:36',out[40].get('9:36'))
