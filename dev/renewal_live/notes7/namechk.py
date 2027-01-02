# 주석가 이름을 대던 문장이 사라졌는지 보는 점검 (2027-01-02, 사용자 “원문 인터넷에서 확인해서 쓴 건데”)
# python3 namechk.py <새 bible 폴더> 책 장|all … [--base 옛 bible 폴더|--rev 커밋] [--json 낼파일]
# 옛 카드의 문장 가운데 주석가 이름이 들었는데 새 카드 어디에도 그 이름이 없으면 적는다. 일부러 뺀 것(원문과 어긋남)은 nt/name_ok.json {"카드 id|이름":"까닭"}.
import sys,json,glob,re,os,subprocess
H=os.path.dirname(os.path.abspath(__file__)); R='/home/claude/kjy14788'
NM={'엘리콧':'엘리콧','벤슨':'벤슨','풀핏|펄핏|풀핏 주석':'풀핏','웨슬리':'웨슬리','매튜 풀':'매튜 풀','케임브리지':'케임브리지','라시(?![가-힣]야|아)':'라시','스펄전':'스펄전','반스':'반스',
 '칼뱅|칼빈':'칼뱅','존 길':'존 길','매튜 헨리':'매튜 헨리','카일':'카일','제이미슨|JFB':'JFB','클라크':'클라크','틴데일':'틴데일','스코필드':'스코필드','엑스포지터':'엑스포지터','밀그롬':'밀그롬','람반|나흐마니데스':'람반','이븐 에즈라':'이븐 에즈라','색스':'색스','켈러':'켈러'}
def strs(x):
    if isinstance(x,str): yield x
    elif isinstance(x,list):
        for y in x: yield from strs(y)
    elif isinstance(x,dict):
        for k,y in x.items():
            if k not in('src','r'): yield from strs(y)
def names(t): return {n for p,n in NM.items() if re.search(p,t)}
def main(a):
    base=f'{R}/bible'; rev=None; out=None
    for o in('--base','--rev','--json'):
        if o in a:
            i=a.index(o); v=a[i+1]; a=a[:i]+a[i+2:]
            if o=='--base': base=v
            elif o=='--rev': rev=v
            else: out=v
    N={}
    for f in glob.glob(f'{a[0]}/nt/*.json'): N.update(json.load(open(f)))
    ok=json.load(open(f'{H}/nt/name_ok.json')) if os.path.exists(f'{H}/nt/name_ok.json') else {}
    res=[]
    def rd(p): return json.loads(subprocess.run(['git','-C',R,'show',f'{rev}:bible/{p}'],capture_output=True,text=True).stdout) if rev else json.load(open(f'{base}/{p}'))
    OLD={}
    for f in sorted(glob.glob(f'{R}/bible/nt/*.json')):
        try: OLD.update(rd('nt/'+os.path.basename(f)))
        except Exception: pass
    for b,c in zip(map(int,a[1::2]),a[2::2]):
        X=rd(f'x/{b:02d}.json')
        for ch in (X if c=='all' else [c]):
            ids={}
            for v,L in X.get(str(ch),{}).get('ln',{}).items():
                for l in L: ids.setdefault(l[0],v)
            for i,v in ids.items():
                if i not in OLD or i not in N: continue
                if any(r['id']==i for r in res): continue
                new=' '.join(strs(N[i])); gone=names(' '.join(strs(OLD[i])))-names(new)
                gone={g for g in gone if f'{i}|{g}' not in ok}
                if not gone: continue
                ss=[s.strip() for t in strs(OLD[i]) for s in re.split(r'(?<=[.!?])\s+',t) if names(s)&gone]
                if ss: res.append({'b':b,'c':int(ch),'v':v,'id':i,'gone':sorted(gone),'old':ss,'src':OLD[i].get('src')})
    if out: json.dump(res,open(out,'w'),ensure_ascii=False,indent=1)
    import collections
    print('카드',len(res),'문장',sum(len(r['old']) for r in res),dict(collections.Counter(g for r in res for g in r['gone']).most_common()))
    return res
if __name__=='__main__': sys.exit(1 if main(sys.argv[1:]) else 0)
