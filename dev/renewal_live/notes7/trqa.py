# 새로 옮기기 검사. python3 notes7/trqa.py ntt42001
import json, os, re, sys, collections
R = '/home/claude/renewal'; N = f'{R}/notes7'; sys.path.insert(0, N); import proseqa
fid = sys.argv[1]; pk = json.load(open(f'{N}/nt/one/{fid}.json')); err = []; warn = []; T = {}
for i, l in enumerate(open(f'{N}/nt/tr/{fid}.jsonl'), 1):
    if not l.strip(): continue
    try: r = json.loads(l)
    except Exception as e: err.append(f'{i}번째 줄 JSON 오류 {e}'); continue
    if 'h' in r and 'v' not in r:
        H = r['h']
        for z in H:
            if not (isinstance(z, list) and len(z) == 2 and 1 <= len(z[1]) <= 16): err.append(f'소제목 꼴·길이 {z}')
        if [z[0] for z in H] != sorted({z[0] for z in H}) or H[0][0] != 1 or len(H) > 7: err.append('소제목 차례·개수')
        continue
    if r.get('v') in T: err.append(f'{r["v"]}절이 두 번')
    T[r.get('v')] = r
if 'H' not in dir(): err.append('소제목 줄 {"b","c","h":[…]} 없음')
b, c = pk['b'], pk['c']; V = {v['v']: v for v in pk['절마다']}
miss = [v for v in V if v not in T]
if miss: err.append(f'빠진 절 {miss}')
mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
for v, r in T.items():
    if v in V: mz[c - 1]['v'][v - 1] = r.get('new') or ''
proseqa._MZ[(f'{R}/app/bible', b)] = mz
opened = 0
for v in sorted(T):
    r = T[v]; t = r.get('new') or ''; o = V.get(v)
    if not o: err.append(f'없는 절 {v}'); continue
    if not t.strip() or not (r.get('lit') or '').strip(): err.append(f'{v}절 new·lit 없음'); continue
    if r.get('바뀐 정도') not in ('그대로', '다듬음', '뜻이 달라짐'): err.append(f'{v}절 바뀐 정도 값')
    if r.get('바뀐 정도') == '그대로' and t != o['지금']: err.append(f'{v}절 ‘그대로’인데 글이 다름')
    if re.search(r'  |\n\n|\n | \n|[ㅋㅎ]{2}', t): err.append(f'{v}절 빈칸·줄 이상')
    for m in re.finditer(r'\(([^()]*)\)', t):
        if len(m.group(1)) > 14: err.append(f'{v}절 괄호 풀이 14자 넘음 [{m.group(1)}]')
    nl = t.count('\n') + 1
    if len((r.get('까닭') or '')) < 25: err.append(f'{v}절 까닭이 없거나 몇 마디뿐')
    for x in t.split('\n'):
        if len(x) > 85: warn.append(f'{v}절 줄이 김 {len(x)}자')
    if re.search(r'["\']', t): err.append(f'{v}절 곧은 따옴표')
    if re.search(r'에 의해|하는 바|에 있어서|가지고 있(?!던 것)|것이 되', t): warn.append(f'{v}절 번역투로 보이는 말')
    for ch in t:
        if ch == '“':
            if opened: err.append(f'{v}절 큰따옴표가 닫히기 전에 또 열림')
            opened = 1
        if ch == '”':
            if not opened: err.append(f'{v}절 열지 않은 큰따옴표를 닫음')
            opened = 0
    ls = t.split('\n')
    for e in r.get('sp') or []:
        if not isinstance(e, list) or len(e) < 4 or not 0 <= e[0] < nl: err.append(f'{v}절 sp 꼴 {e}'); continue
        if e[3] == 'speech' and '“' not in ls[e[0]]: err.append(f'{v}절 sp 줄 {e[0]}에 여는 큰따옴표 없음')
    for i, x in enumerate(ls):
        if '“' in x and not any(e[0] == i for e in r.get('sp') or [] if isinstance(e, list)): warn.append(f'{v}절 {i}번째 줄 대사에 말하는 사람(sp) 없음')
    for cd in o['밑줄 카드']:
        w = cd['밑줄 낱말']
        if w not in t:
            n = (r.get('ln') or {}).get(w)
            if n is None: err.append(f'{v}절 밑줄 낱말 ‘{w}’가 새 본문에 없음 — ln 으로 이어 주세요')
            elif n and n not in t: err.append(f'{v}절 ln ‘{n}’이 새 본문에 없음')
    if 'krvdiff' not in r: err.append(f'{v}절 krvdiff(개역과 달라진 곳) 칸 없음')
    for d in r.get('krvdiff') or []:
        if d.get('갈래') not in ('뜻', '낱말', '말투만'): err.append(f'{v}절 krvdiff 갈래 값'); continue
        if re.sub(r'\s', '', d.get('krv') or '') not in re.sub(r'\s', '', o['개역한글']): err.append(f'{v}절 krvdiff krv 가 개역 글자와 다름 [{(d.get("krv") or "")[:20]}]')
        if not d.get('now') or d['now'] not in t: err.append(f'{v}절 krvdiff now 가 새 본문에 없음 [{(d.get("now") or "")[:20]}]')
        elif d['갈래'] == '뜻' and not any(d['now'] in (z.get('now') or '') or (z.get('now') or '\0') in d['now'] for z in r.get('vn') or []): err.append(f'{v}절 ‘뜻’이 달라진 "{d["now"][:20]}"에 절 풀이 없음')
    if re.search(r'나리(?![가-힣]*꽃)|큰일 났다|음란한 세대|복 받은 사람', t): err.append(f'{v}절 통일어와 다른 말')
    if t != o['지금'] and not r.get('krvdiff') and re.sub(r'\W', '', t)[:12] != re.sub(r'\W', '', o['개역한글'])[:12]: warn.append(f'{v}절 krvdiff 가 비어 있음 — 정말 개역과 같은지')
    for z in r.get('vn') or []:
        w = f'{v}절 풀이'
        if z.get('m') not in ('개역과 달라진 곳', '원어 해석', '사본 차이'): err.append(f'{w} m 값')
        if z.get('now') and z['now'] not in t: err.append(f'{w} now 가 새 본문에 없음 [{z["now"][:20]}]')
        if z.get('krv') and re.sub(r'\s', '', z['krv']) not in re.sub(r'\s', '', o['개역한글']): err.append(f'{w} krv 가 개역 글자와 다름 [{z["krv"][:20]}]')
        if len(z.get('t') or '') < 110: err.append(f'{w} 너무 짧음 {len(z.get("t") or "")}자')
        for f in ('he', 'rd', 'gl', 'now'):
            if not z.get(f) and z.get('m') != '사본 차이': err.append(f'{w} {f} 없음')
        if '개역' not in (z.get('t') or '') and z.get('m') == '개역과 달라진 곳': err.append(f'{w} 개역 비교 없음')
        err += proseqa.check(z.get('t'), w, b)
        if re.search(r'그림(이라|을 살|대로|이 사라)|느낌을 살|느낌이라', z.get('t') or ''): err.append(f'{w} ‘그림·느낌’을 근거로 댐(NTTR 2-5·2-7절)')
        for a in z.get('alt') or []:
            if not a.get('r') or not a.get('g'): err.append(f'{w} 다른 번역 칸 빠짐')
if opened: err.append('장 끝까지 닫히지 않은 큰따옴표')
if not os.path.exists(f'{N}/nt/log/{fid}.md'): err.append('기록 없음')
for e in err: print('오류', e)
for w in warn: print('살펴볼 것', w)
print(dict(collections.Counter(r.get('바뀐 정도') for r in T.values())), '절 풀이', sum(len(r.get('vn') or []) for r in T.values())); print('오류', len(err))
