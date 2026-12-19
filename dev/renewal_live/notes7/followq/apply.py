import json,re,sys
sys.path.insert(0,'.')
from data import D
BOOK=r'(창|출|레|민|신|수|삿|롬|벧전|벧후|히|약|겔|렘|마|눅|행|말|계|호|삼상|삼하|왕상|요|고전|사|시|잠)'
bad=0
for k,(ps,src) in D.items():
    for p in ps:
        # bare ch:v: digits:digits not preceded by book abbreviation (allow ranges/semicolon chains like '창 6:5; 8:21')
        for m in re.finditer(r'(\d+:\d+)',p):
            pre=p[max(0,m.start()-12):m.start()]
            if not re.search(BOOK+r' (\d+:\d+[–\-]?\d*(, ?\d+)*; )*$',pre) and not re.search(BOOK+r' $',pre):
                print('BARE?',k,pre+'|'+m.group(1)); bad+=1
        t=re.sub(r'‘[^’]*’|“[^”]*”|\([^)]*\)','',p).strip()
        if not t.endswith('요.'): print('END?',k,t[-30:]); bad+=1
        for s in re.split(r'(?<=[.?!])\s',t):
            if re.search(r'(다|니다)\.$',s): print('DA?',k,s[-40:]); bad+=1
print('bad',bad)
if '--write' in sys.argv and bad==0:
    for k,(ps,src) in D.items():
        f=f'/home/claude/renewal/notes3/out/sw-01-{k}.json'
        d=json.load(open(f))
        assert not any(x['h']=='이어지는 물음' for x in d['deep']),k
        d['deep'].append({'h':'이어지는 물음','p':ps})
        have={x['t'] for x in d['src']}
        d['src'].extend([x for x in src if x['t'] not in have])
        s=json.dumps(d,ensure_ascii=False,indent=1)
        json.loads(s)
        open(f,'w').write(s)
    print('written',len(D))
