# 무명 출처 정리(ntx) 꾸러미: 마태 카드의 '누가 말했는지 없는 남의 말' 문장 + 이름 없는 '설교자·주석가의 관점' 문단
import json, re, sys
sys.path.insert(0, '/home/claude/renewal/notes7'); import anon
R = '/home/claude/renewal'; V = f'{R}/' + (sys.argv[1] if len(sys.argv) > 1 else 'vbase3')
d = json.load(open(f'{V}/nt/40.json'))
NAMEPAT = re.compile(r'칼뱅|루터|웨슬리|스펄전|켈러|로이드존스|매튜 헨리|헨리|아우구스티누스|크리소스토무스|크리소스토모스|아퀴나스|마이어|벵겔|반스|엘리콧|풀핏|펄핏|길(?:은|도|의|이)|제이미슨|JFB|벤슨|클라크|케임브리지|엑스포지터스|빈센트|예레미아스|히에로니무스|오리게네스|이레네우스|테르툴리아누스|본회퍼|카슨|프랜스|키너|장진명|유기성|매클래런|라일|헨드릭슨|모리스|톰 라이트|N\. T\. 라이트|IVP|콘스터블|풀(?:은|도|의)|웨스트민스터|하이델베르크|트리엔트|아우크스부르크|가톨릭|정교회|개혁파|루터파|침례|오순절|세대주의|유대 전통|탈무드|미쉬나|랍비|요세푸스|필론|에우세비우스|유세비우스')
ranges = [tuple(map(int, x.split('_'))) for x in sys.argv[2:]] or [(1, 4), (5, 7), (8, 11), (12, 15), (16, 19), (20, 23), (24, 26), (27, 28)]
def ch(k):
    m = re.match(r'n[tn]-40-0*(\d+)-', k); return int(m.group(1)) if m else 0
for a, b in ranges:
    fid = f'ntx40_{a}_{b}'; items = []; nflag = 0
    for k, v in d.items():
        if not re.match(r'n[tn]-40-', k) or not (a <= ch(k) <= b): continue
        flags = []
        for bl in v.get('bl') or []:
            for it in bl.get('it') or []:
                h = it.get('h') or bl.get('h') or ''
                for p in it.get('p') or []:
                    if not isinstance(p, str): continue
                    for s in anon.find(p): flags.append({'kind': '무명 문장', 'h': h, 'text': s})
                    if '설교자·주석가' in h and not NAMEPAT.search(p):
                        flags.append({'kind': '이름 없는 설교자·주석가 문단', 'h': h, 'text': p})
        if flags:
            nflag += len(flags)
            items.append({'id': k, 'flags': flags, 'src': v.get('src'), 'card': v.get('bl'), 'head': {x: v.get(x) for x in ('t', 'term', 'w', 'v') if x in v}})
    json.dump({'bundle': fid, 'cards': items}, open(f'{R}/notes7/nt/xpk/{fid}.json', 'w'), ensure_ascii=False, indent=1)
    print(fid, '카드', len(items), '걸린 것', nflag)
