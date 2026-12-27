import re,json,glob,os,sys
B=sys.argv[3] if len(sys.argv)>3 else '01'; L=[int(a) for a in sys.argv[1].split(',')]; sfx=sys.argv[2]
t=open('/tmp/ovT.log').read()
bad=re.findall(r"\('(cfix|add|kp)', '(ntv\d{5}[abc]|ntx\d{5})', '([^']+)', '([^']{0,30})",t); print('못 붙임',len(bad)); [print(' ',b) for b in bad[:40]]
x=json.load(open('/tmp/ovT/bible/x/'+B+'.json')); mz=json.load(open('/tmp/ovT/bible/mz/'+B+'.json'))
nt={}
for f in glob.glob('/tmp/ovT/bible/nt/*.json'): nt.update(json.load(open(f)))
W=['이 카드를 쓴','이 카드는','달린 카드예요','여기에도 걸었','꾸러미','검증자','biblehub','BibleHub','Bible Hub','총괄','손보기']
tot=0;miss=[];left=[]
for c in L:
    ch=x[str(c)]; tx=mz[c-1]['v']
    bl=[(v,l[1]) for v,ls in ch['ln'].items() for l in ls if l[1] not in tx[int(v)-1]]
    bv=[(v,n.get('now')) for v,ns in ch.get('vn',{}).items() for n in ns if n.get('now') and re.sub(r'\s+',' ',n['now']) not in re.sub(r'\s+',' ',tx[int(v)-1])]
    ids={l[0] for ls in ch['ln'].values() for l in ls}
    s=json.dumps({k:v for k,v in ch.items() if k not in ('dp',)},ensure_ascii=False)+''.join(json.dumps(nt.get(i,{}),ensure_ascii=False) for i in ids)
    wk={w:s.count(w) for w in W if w in s}
    alltxt=re.sub(r'\s+',' ',' '.join(tx)); one=ch.get('one','')
    oneok=all(p.strip() in alltxt for p in re.split(r'(?<=[.?!”])\s+',one) if p.strip())
    for q in sfx:
        p=f'notes7/nt/cfix/ntv{B}{c:03d}{q}.jsonl'
        if not os.path.exists(p): continue
        rows=[json.loads(l) for l in open(p) if l.strip()]
        for n,r in enumerate(rows):
            cd=json.dumps(nt.get(r['id'],{}),ensure_ascii=False); nw=r.get('new') or ''
            if nw:
                tot+=1
                if not all(json.dumps(pp,ensure_ascii=False)[1:-1] in cd for pp in nw.split('\n\n')) and not any(z['id']==r['id'] for z in rows[n+1:]): miss.append((c,q,r['id'],nw[:28]))
            o=json.dumps(r['old'],ensure_ascii=False)[1:-1]
            if o in cd and r['old'] not in nw and not any(z['id']==r['id'] and r['old'] in (z.get('new') or '') for z in rows[n+1:]): left.append((c,q,r['id'],r['old'][:28]))
    new=[]
    for q in sfx:
        p=f'notes7/nt/new/ntv{B}{c:03d}{q}.jsonl'
        if os.path.exists(p): new+=[json.loads(l) for l in open(p) if l.strip()]
    cards=[r for r in new if r.get('card')]; okc=sum(1 for r in cards if any(l[1]==r['term'] and l[0].startswith('nn-') for l in ch['ln'].get(str(r['v']),[])))
    print(c,'밑줄',sum(len(l) for l in ch['ln'].values()),'새 답',len(cards),'/',okc,'없는 밑줄',bl,'없는 풀이',bv,'작업 말',wk,'머리',oneok,'밑줄 없는 절',[i for i in range(1,len(tx)+1) if not ch['ln'].get(str(i))])
    if not oneok: print('   one:',one)
print('고친 글 줄',tot,'화면에 없는 줄',len(miss)); [print(' ',m) for m in miss[:30]]
print('옛 글이 남은 줄',len(left)); [print(' ',m) for m in left[:30]]
