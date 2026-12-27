# 켈러 표시(kp)가 있는 절에 그 카드가 정말 걸려 있는지, 까닭 줄(kw)의 카드가 그 장 kp 에 있는지. python3 tools/kpchk.py /tmp/ovT/bible 02 [장…]
import json,sys
x=json.load(open(f'{sys.argv[1]}/x/{sys.argv[2]}.json')); cs=sys.argv[3:]
for c,X in x.items():
    if cs and c not in cs: continue
    kp=X.get('kp') or {}; ids=set()
    for v,L in kp.items():
        have={a[0] for a in X.get('ln',{}).get(v,[])}
        for i in L:
            ids.add(i)
            if i not in have: print('초록만 남음',f'{c}:{v}',i)
    for i in X.get('kw') or {}:
        if i not in ids: print('표시 없는 까닭 줄',c,i)
