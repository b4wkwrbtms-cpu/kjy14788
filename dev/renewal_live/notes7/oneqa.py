# 신약 장 쓰기 한 번에 검사(12-26). python3 notes7/oneqa.py ntw42001a
# 옛 검사(ntrqa·ntkqa)를 그대로 돌리고, NTONE.md 의 새 칸(답 문장·근거 장부·IVP 전부·인용 글자·속마음)을 더 본다.
import json, os, re, sys, subprocess, glob
R = '/home/claude/renewal'; N = f'{R}/notes7'; sys.path.insert(0, N); fid = sys.argv[1]
import proseqa, srcsent, ulqa
pk = json.load(open(f'{N}/nt/one/{fid}.json')); b, c = pk['b'], pk['c']; x, y = pk['맡은 절']; err = []; warn = []
def rows(kind):
    p = f'{N}/nt/{kind}/{fid}.jsonl'; out = []
    for i, l in enumerate(open(p) if os.path.exists(p) else [], 1):
        if l.strip():
            try: out.append(json.loads(l))
            except Exception as e: err.append(f'{kind} {i}번째 줄 JSON 오류 {e}')
    return out
for q in ('ntrqa', 'ntkqa'):
    p = subprocess.run(['python3', f'{N}/{q}.py', fid], capture_output=True, text=True); o = p.stdout.splitlines()
    if p.returncode: err.append(f'{q} 가 멈춤: {p.stderr.strip().splitlines()[-1] if p.stderr else ""}')
    err += [f'[{q}] ' + re.sub(r'^(오류| -)\s*', '', l) for l in o if (l.startswith('오류 ') and not re.fullmatch(r'오류 \d+', l.strip())) or l.startswith(' - ')]
    warn += [l[6:].strip() for l in o if l.startswith('살펴볼 것')]
ALL = {}
for f in glob.glob(f'{R}/app/bible/nt/*.json'): ALL.update(json.load(open(f)))
NEW = rows('new'); CF = rows('cfix'); ADD = rows('add'); newc = {f'new:{r["term"]}': r for r in NEW if not r.get('link')}
own = pk['이 장 카드 전문(모든 문단을 보고 고칠 것)']
FULL = {r['id'] for r in NEW if r.get('id') and not r.get('link')}   # 통째로 새로 쓴 옛 카드
for k_ in own:
    if k_ not in FULL: err.append(f'이 장 옛 카드 {k_} 는 nt/new 에 "id" 를 넣어 통째로 새로 써요(NTONE 4-1)')
for k_ in FULL - set(own): err.append(f'nt/new 의 id {k_} 는 내 부분의 이 장 카드가 아님')
for r_ in CF + ADD:
    if r_.get('id') in FULL: err.append(f'{r_["id"]} 는 통째로 새로 썼으니 cfix·add 를 내지 않아요')
own = {k_: v_ for k_, v_ in own.items() if k_ not in FULL}
def paras(cd): return [(it.get('h') or '본문 해설', p) for s in cd.get('bl') or [] for it in s.get('it') or [] for p in it.get('p') or []]
# 1. 독자 글 전부: 문단 검사 + 인용 글자(책 가리지 않음)
texts = []
for k, r in newc.items():
    texts += [(k, f'{r["v"]}절 새 카드 요점', r['card'].get('s') or '')] + [(k, f'{r["v"]}절 새 카드 {h}', p) for h, p in paras(r['card'])]
texts += [(r['id'], f'add {r["id"]} {r.get("h")}', p) for r in ADD for p in r.get('p') or []] + [(r['id'], f'cfix {r["id"]}', r['new']) for r in CF if r.get('new')]
why = [(r['link'], f'{r["v"]}절 연결 설명', r.get('why') or '') for r in NEW if r.get('link')]
TX = {}   # 이 묶음이 고친 본문 기준으로 인용을 본다
def apply():
    mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
    for kind in ('sub', 'rev'):
        for f in sorted(glob.glob(f'{N}/nt/{kind}/{fid[:8]}*.jsonl')):
            for l in open(f):
                if l.strip():
                    try: r = json.loads(l)
                    except Exception: continue
                    t = mz[r['c'] - 1]['v'][r['v'] - 1]
                    if r.get('old') and t.count(r['old']) == 1: mz[r['c'] - 1]['v'][r['v'] - 1] = t.replace(r['old'], r.get('new') or '')
    return mz
proseqa._MZ[(f'{R}/app/bible', b)] = apply()
QB = re.compile(r'[‘“]([^’”‘“]{6,200})[’”]\s?\((?:([가-힣]+)\s?)?(\d+):(\d+)(?:[–-](\d+))?\)')
for cid, w, p in texts + why:
    for e in proseqa.check(p, w, b): err.append(e)
    for m in QB.finditer(p):   # 긴 인용(큰따옴표 포함)도 글자 대조
        if '개역' in p[max(0, m.start() - 16):m.start()] or re.search(r'[Ͱ-Ͽἀ-῿א-ת]', m.group(1)): continue
        bb = proseqa.AB.get(m.group(2)) if m.group(2) else b
        if not bb: continue
        t = ''.join(proseqa.verse(bb, int(m.group(3)), v) or '' for v in range(int(m.group(4)), int(m.group(5) or m.group(4)) + 1))
        for seg in re.split(r'\s*…\s*', m.group(1)):
            if t and len(proseqa._N(seg)) >= 4 and proseqa._N(seg) not in proseqa._N(t): err.append(f'인용이 지금 본문과 다름 {w} [{seg[:30]}]({m.group(3)}:{m.group(4)})'); break
    for s in srcsent.sentences(p):   # 속마음·까닭: 본문 근거(장:절·N절)나 '말하지 않' 이 같은 문단에 없으면 살펴볼 것
        if re.search(r'(싶어|느꼈|느껴서|두려워서|부끄러워|창피|걱정|속으로|마음먹|결심|의심했|실망|서운|기대했|원했|바랐|하려고 |하려는 뜻|까닭이에요|때문이에요|때문이었|일부러)', s) and not re.search(r'\d+:\d+|\d+절|말하지 않|읽을 수|볼 수', s):
            warn.append(f'속마음·까닭을 단정했는지(NTONE 8절) {w}: {s[:70]}')
# 2. 물음 표: 답 문장이 맨 먼저 보이는 글 안에 있는가
Q = rows('ulq')
LNK = {(r['v'], r['term']): r for r in NEW}
for r in rows('xlink'): LNK[(r['v'], r['term'])] = dict(r, link='x')
_, LN = ulqa._load(b, c)
for q in Q:
    v = q.get('v')
    if not q.get('q'):
        if not q.get('why0'): err.append(f'물음 표 {v}절: 물음이 없으면 why0(왜 없는지)를 적어요')
        continue
    if not str(q['q']).strip().endswith('?'): err.append(f'물음 표 {v}절: q 가 물음표로 끝나지 않음')
    r = LNK.get((v, q.get('term'))); first = ''
    if r: first = (r.get('why') if r.get('link') else r['card'].get('s')) or ''
    else:
        l = next((l for l in LN.get(str(v), []) if l[1] == q.get('term')), None)
        if l:
            cd = own.get(l[0]) or ALL.get(l[0]) or {}; first = (l[3] if len(l) > 3 and l[3] else cd.get('s')) or ''
            for z in CF:
                if z['id'] == l[0]: first = first.replace(z['old'], z['new'])
    if not first: err.append(f'물음 표 {v}절 "{q["q"][:24]}": 밑줄 "{q.get("term")}"에 걸린 카드나 연결이 없음')
    elif len(q.get('ans') or '') < 12 or q['ans'].strip() not in first: err.append(f'물음 표 {v}절 "{q["q"][:24]}": ans 가 맨 먼저 보이는 글(요점 s 또는 why)에 글자 그대로 없음')
seen = {}
for q in Q:
    a = q.get('ans')
    if a and a in seen and seen[a] != q['v']: warn.append(f'같은 답 문장을 두 절에 씀 {seen[a]}절·{q["v"]}절')
    if a: seen.setdefault(a, q['v'])
nq = sum(1 for q in Q if q.get('q'))
if nq < (y - x + 1) * .6: warn.append(f'물음이 있는 절이 적음({nq}/{y - x + 1}) — 처음 읽는 사람의 눈으로 다시 봐요')
# 3. 근거 장부: 이름 붙은 문장마다 원문
LED = rows('led'); bys = {}
for r in LED: bys.setdefault(r.get('sent', '').strip(), []).append(r)
need = []
for cid, w, p in texts + why:
    fake = {'bl': [{'s': '', 'it': [{'p': [p]}]}]}
    need += [(cid, w, s, ns) for _, _, s, ns in srcsent.named(fake)]
gone = {(r['id'], s) for r in CF for s in srcsent.sentences(r['old'])}
for cid, cd in own.items():
    rep = {r.get('h') for r in ADD if r['id'] == cid and r.get('mode') == 'replace'}
    need += [(cid, f'옛 카드 {cid}', s, ns) for _, h, s, ns in srcsent.named(cd) if (cid, s) not in gone and (h or '본문 해설') not in rep]
OKSRC = ['웹', '켈러 원고', '설교 원고', 'IVP 쪽', '사전·원문', '본문', '서재']
for cid, w, s, ns in need:
    ls = bys.get(s.strip())
    if not ls: err.append(f'근거 장부에 없음 {w} {ns}: {s[:60]}'); continue
    ev = [e for r in ls for e in r.get('근거') or []]
    if any(r.get('판정') == '인용 아님' for r in ls): continue
    for nm in ns:
        if not any(nm in (e.get('who') or '') or (e.get('who') or '') in nm and e.get('who') for e in ev): err.append(f'장부: "{nm}" 의 근거 줄 없음 {w}: {s[:40]}')
    for e in ev:
        if e.get('자료') not in OKSRC: err.append(f'장부: 자료 값 {e.get("자료")} (고를 것 {OKSRC})')
        if e.get('자료') == '서재':   # 12-26 로컬 주석: 인용이 그 글에 글자 그대로 있는지 기계로 확인(검증자가 다시 열 필요 없음)
            import seojae as SJ
            try: ok_, msg_ = SJ.quote_ok(e.get('work', ''), int(e.get('b', b)), int(e.get('c', c)), int(e.get('v', 0)), e.get('orig', ''))
            except Exception as ex_: ok_, msg_ = False, str(ex_)
            if not ok_: err.append(f'장부: 서재 인용이 그 글에 없음({msg_}) {e.get("work")} {e.get("c", c)}:{e.get("v")} {s[:40]}')
        if e.get('자료') == '웹' and not str(e.get('url', '')).startswith('http'): err.append(f'장부: 웹 근거에 url 없음 {s[:40]}')
        if len(e.get('orig') or '') < 12: err.append(f'장부: orig(원문 문장) 없음·짧음 {s[:40]}')
        if e.get('자료') in ('켈러 원고', '설교 원고', 'IVP 쪽') and not e.get('where'): err.append(f'장부: where 없음 {s[:40]}')
        if 'wikipedia' in str(e.get('url', '')) and '위키백과' not in s: err.append(f'장부: 위키백과로 이름을 댐 {s[:40]}')
# 4. IVP 대목 전부
keys = [e['key'] for e in pk['IVP 대목']]; L = rows('ivpl'); WHY = ['이 장 언급 아님(스캔 오독)', '지나가는 언급', '이미 카드에 있음', '이 절 풀이에 보탤 것이 없음']
for k in keys:
    if sum(1 for r in L if r.get('key') == k) != 1: err.append(f'IVP 대목 {k} 판정 줄이 꼭 하나여야 함')
sadd = {}
for r in rows('srcadd'): sadd.setdefault(r['id'], []).extend(str(z[0]) for z in r.get('add') or [])
for r in L:
    if r.get('판정') not in ('넣음', '뺌'): err.append(f'IVP {r.get("key")} 판정 값'); continue
    if r['판정'] == '뺌' and r.get('why') not in WHY: err.append(f'IVP {r["key"]} 뺀 까닭은 넷 중 하나 {WHY}')
    if r.get('why') != WHY[0] and (len(r.get('요지') or '') < 20 or not r.get('항목')): err.append(f'IVP {r["key"]} 요지·항목 없음')
    if r['판정'] == '넣음':
        cid = r.get('card') or ''; cd = newc[cid]['card'] if cid in newc else own.get(cid)
        if cd is None: err.append(f'IVP {r["key"]} 넣은 카드가 내 카드가 아님 {cid}'); continue
        st = ' '.join(str(z[0]) for z in cd.get('src') or []) + ' '.join(sadd.get(cid, []))
        if f'IVP 성경신학사전 「{r.get("항목")}」' not in st: err.append(f'IVP {r["key"]} 출처 칸에 `IVP 성경신학사전 「{r.get("항목")}」` 없음')
# 5. 되풀이 연결, 옛 카드 작업 말
for r in rows('xlink'):
    if not r.get('why') or not r.get('lemma'): err.append(f'xlink 칸 빠짐 {r}')
W = re.compile(r'이번에는? (?:확인|직접|읽)|확인하지 못했|읽지 못했|이 카드(?:는|가)|후대 랍비 문헌에 많이')
for cid, cd in own.items():
    rep = {r.get('h') for r in ADD if r['id'] == cid and r.get('mode') == 'replace'}
    for h, p in paras(cd):
        if h in rep: continue
        for z in CF:
            if z['id'] == cid: p = p.replace(z['old'], z['new'])
        m = W.search(p)
        if m: err.append(f'옛 카드에 작업 말이 남음 {cid} [{p[max(0, m.start() - 20):m.end() + 10]}]')
    if re.search(r'bin \d|MorphGNT|블로그|확인|읽고 요약', json.dumps(cd.get('src'), ensure_ascii=False)) and not any(r['id'] == cid for r in rows('src')): err.append(f'옛 카드 출처 칸에 작업 기록 {cid} — nt/src 로 완성본')
# 12-26 밤(사용자 "히브리원어 시제랑 이런건 싹 뺀거같던데" → "당연히 다채워야지"): 원어 상자가 있는 카드는 꼴·쓰임 풀이가 있어야 함
GR = re.compile(r'현재|미완료|부정과거|완료|수동|중간|가정법|명령|분사|단수|복수|여격|속격|대격|주격|미래|희구|니팔|피엘|푸알|히필|호팔|히트파엘|와우 연속|연계형|부정어|물음을 알리는|청유|지시형|불변화사')
for r in NEW:
    if r.get('link') or not (r.get('card') or {}).get('tm'): continue
    cd = r['card']; hs = [it.get('h') for sec in cd.get('bl') or [] for it in sec.get('it') or []]; txt = json.dumps(cd.get('bl'), ensure_ascii=False)
    if '시제·문법이 보여 주는 의미' not in hs and '실제 용례와 당시 배경' not in hs: err.append(f'{r["v"]}절 ‘{r["term"]}’ 원어 상자가 있는데 ‘시제·문법이 보여 주는 의미’도 ‘실제 용례와 당시 배경’도 없음(NTONE 원어 여섯 단계)')
    if '시제·문법이 보여 주는 의미' in hs and not GR.search(txt): err.append(f'{r["v"]}절 ‘{r["term"]}’ 시제·문법 칸에 꼴 이름이 없음(뜻을 먼저 쉬운 말로, 이름은 뒤에)')
err = list(dict.fromkeys(err)); warn = list(dict.fromkeys(warn))
for e in err: print('오류', e)
for w in warn: print('살펴볼 것', w)
print(json.dumps({'절': y - x + 1, '물음': nq, '새 카드': len(newc), '연결': sum(1 for r in NEW if r.get('link')), '장부 문장': len(need), 'IVP 넣음': sum(r.get('판정') == '넣음' for r in L), 'IVP 뺌': sum(r.get('판정') == '뺌' for r in L)}, ensure_ascii=False)); print('오류', len(err), '살펴볼 것', len(warn))
