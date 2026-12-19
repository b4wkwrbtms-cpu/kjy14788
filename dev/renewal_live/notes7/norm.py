# 전권 훑기 카드 꼴 바로잡기: also 는 글자열만. [주소, 낱말] 꼴은 alt 로 옮긴다. 빌드 전에 돌린다.
import json, glob, re
n = 0
for f in glob.glob('/home/claude/renewal/notes3/out/sw-*.json'):
    o = json.load(open(f)); al = o.get('also')
    if isinstance(al, str): o['also'] = [al]; al = o['also']; ch = True
    else: ch = False
    if al and any(not isinstance(r, str) for r in al):
        o['alt'] = (o.get('alt') or []) + [list(r)[:2] for r in al if isinstance(r, (list, tuple)) and len(r) >= 2 and all(isinstance(x, str) for x in r[:2])]
        o['also'] = [r for r in al if isinstance(r, str)]; ch = True
    if o.get('alt') and any(not (isinstance(r, (list, tuple)) and len(r) == 2) for r in o['alt']):
        o['alt'] = [list(r) for r in o['alt'] if isinstance(r, (list, tuple)) and len(r) == 2]; ch = True
    for it in (o.get('src') or []):   # 출처에 우리 도구 경로가 섞이면 지운다
        if isinstance(it, dict) and isinstance(it.get('t'), str):
            t2 = re.sub(r'\s*\(?(?:tools|notes\d)/[\w./]+\.py\)?(?:\s*(?:으로|로))?', '', it['t']).replace(' ,', ',').strip(' ,')
            if t2 != it['t']: it['t'] = t2; ch = True
    if ch: json.dump(o, open(f, 'w'), ensure_ascii=False); n += 1; print('고침', f.split('/')[-1])
print('바로잡은 카드', n)
