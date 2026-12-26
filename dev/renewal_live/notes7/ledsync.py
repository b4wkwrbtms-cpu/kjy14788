# 검증 고침을 접은 뒤 장부(led)의 sent 와 물음 표(ulq)의 ans 를 카드의 지금 글자에 맞춘다. python3 ledsync.py ntw42002a
import json,re,sys,difflib
W=sys.argv[1]
rows=[json.loads(l) for l in open(f'nt/new/{W}.jsonl') if l.strip()]
def sents(s): return [x.strip() for x in re.split(r'(?<=[.?!”])\s+',s) if x.strip()]
def texts(o):
    if isinstance(o,str): yield o
    elif isinstance(o,list):
        for x in o: yield from texts(x)
    elif isinstance(o,dict):
        for k,v in o.items():
            if k!='src': yield from texts(v)
card={('new:'+r['term'] if not r.get('id') else r['id']):[s for t in texts(r['card']) for s in sents(t)] for r in rows if not r.get('link')}
for r in rows:
    if r.get('id') and not r.get('link'): card['new:'+r['term']]=card[r['id']]
P=f'nt/led/{W}.jsonl'; L=[json.loads(l) for l in open(P) if l.strip()]; n=0
for d in L:
    ss=card.get(d.get('card'))
    if not ss or d['sent'] in ss or any(d['sent'] in s for s in ss): continue
    whos=[e.get('who','') for e in d.get('근거',[])]
    cand=[s for s in ss if any(w and w[:2] in s for w in whos)] or ss
    best=max(cand,key=lambda s: difflib.SequenceMatcher(None,s,d['sent']).ratio())
    if difflib.SequenceMatcher(None,best,d['sent']).ratio()>0.45: d['sent']=best; n+=1
    else: print('장부 못 맞춤:',d['sent'][:60])
open(P,'w').write('\n'.join(json.dumps(d,ensure_ascii=False) for d in L)+'\n')
P=f'nt/ulq/{W}.jsonl'; U=[json.loads(l) for l in open(P) if l.strip()]; m=0
for q in U:
    if not q.get('q') or not q.get('ans'): continue
    r=[r for r in rows if r['v']==q['v'] and r['term']==q.get('term')]
    if not r: continue
    first=r[0].get('why') or r[0]['card'].get('s','')
    if q['ans'] in first: continue
    ss=sents(first)
    if ss: q['ans']=max(ss,key=lambda s: difflib.SequenceMatcher(None,s,q['ans']).ratio()); m+=1
open(P,'w').write('\n'.join(json.dumps(q,ensure_ascii=False) for q in U)+'\n'); print(W,'장부',n,'물음 표',m)
