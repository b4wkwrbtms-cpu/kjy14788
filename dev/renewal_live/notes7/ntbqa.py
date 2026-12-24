# 보강 검사. python3 notes7/ntbqa.py nti41001  (IVP 보강)   /   python3 notes7/ntbqa.py ntl41001  (근거 장부)
import json, os, re, sys, glob
R = '/home/claude/renewal'; fid = sys.argv[1]
sys.path.insert(0, f'{R}/notes7'); import proseqa
pk = json.load(open(f'{R}/notes7/nt/bpk/{fid}.json')); b, c = pk['b'], pk['c']
err = []; warn = []
ALL = {}
for f in glob.glob(f'{R}/app/bible/nt/*.json'): ALL.update(json.load(open(f)))
HS = ['본문 해설', '시제·문법이 보여 주는 의미', '실제 용례와 당시 배경', '성경 전체에서 이어지는 흐름', '그리스도에게 이어지는 길', '이어지는 물음', '다른 해석과 판단 근거']
def rows(kind):
    p = f'{R}/notes7/nt/{kind}/{fid}.jsonl'; out = []
    if not os.path.exists(p): return out
    for i, l in enumerate(open(p)):
        if l.strip():
            try: out.append(json.loads(l))
            except Exception as e: err.append(f'{kind} {i + 1}번째 줄 JSON 오류 {e}')
    return out
def cardtext(cid): return json.dumps(ALL.get(cid) or {}, ensure_ascii=False)
if not os.path.exists(f'{R}/notes7/nt/log/{fid}.md'): err.append('기록 nt/log 없음')

if fid.startswith('nti'):
    own = {x['id'] for x in pk['이 장 카드(글을 넣을 수 있는 카드)']}; keys = [e['key'] for e in pk['IVP 대목']]
    L = rows('ivpl'); ADD = rows('add'); SA = rows('srcadd'); seen = {}
    if rows('cfix'): err.append('IVP 보강은 있던 글을 고치지 않아요(cfix 금지). 틀린 곳은 기록의 "총괄에게"에 적어요')
    WHY = ['이 장 언급 아님(스캔 오독)', '지나가는 언급', '이미 카드에 있음', '이 절 풀이에 보탤 것이 없음']
    for r in L:
        k = r.get('key'); seen[k] = seen.get(k, 0) + 1; v = r.get('판정')
        if k not in keys: err.append(f'ivpl 없는 대목 {k}'); continue
        if v not in ('넣음', '새 카드 후보', '넘김', '뺌'): err.append(f'ivpl 판정 값 {k}: {v}'); continue
        if v != '뺌' or r.get('why') != WHY[0]:
            if len(r.get('요지') or '') < 20: err.append(f'ivpl 요지(사전이 이 절에 대해 하는 말) 없음·짧음 {k}')
            if not r.get('항목'): err.append(f'ivpl 항목 이름 없음 {k}')
        if v == '넣음':
            if r.get('card') not in own: err.append(f'ivpl 넣음: 이 장 카드가 아님 {k} {r.get("card")}')
            if r.get('h') not in HS: err.append(f'ivpl 넣음: 소제목이 목록에 없음 {k} "{r.get("h")}"')
            if not any(a.get('id') == r.get('card') and a.get('h') == r.get('h') and k in (a.get('ivp') or []) for a in ADD): err.append(f'ivpl 넣음인데 add 줄(같은 card·h, "ivp":["{k}"]) 없음 {k}')
            has = any(r.get('항목', '') in str(y[0]) for y in (ALL.get(r.get('card')) or {}).get('src') or [] if '성경신학사전' in str(y[0]))
            if not has and not any(s.get('id') == r.get('card') and any(f'IVP 성경신학사전 「{r.get("항목")}」' == x[0] for x in s.get('add') or []) for s in SA): err.append(f'ivpl 넣음: 출처 줄 `IVP 성경신학사전 「{r.get("항목")}」` 없음(srcadd) {k}')
        if v == '뺌':
            if r.get('why') not in WHY: err.append(f'ivpl 뺌 사유는 {WHY} 중 하나 {k}')
            if r.get('why') == '이미 카드에 있음' and not (r.get('card') in ALL and r.get('있는 문장', '') and r['있는 문장'] in cardtext(r['card'])): err.append(f'ivpl 뺌(이미 카드에 있음): card 와 "있는 문장"(카드 글자 그대로) 필요 {k}')
        if v == '넘김' and r.get('to') not in ALL: err.append(f'ivpl 넘김: to 카드 없음 {k}')
        if v == '새 카드 후보':
            t = pk['지금 본문'].get(str(r.get('v')), '')
            if not r.get('term') or r['term'] not in t: err.append(f'ivpl 새 카드 후보: term 이 {c}:{r.get("v")} 본문에 없음 {k}')
            if len(r.get('물음') or '') < 10: err.append(f'ivpl 새 카드 후보: 물음 없음 {k}')
    for k in keys:
        if seen.get(k, 0) != 1: err.append(f'대목 {k} 판정 줄이 {seen.get(k, 0)}개(꼭 1개)')
    for a in ADD:
        if a.get('id') not in own: err.append(f'add 이 장 카드가 아님 {a.get("id")}')
        if a.get('mode') not in ('append', 'new'): err.append(f'add mode 는 append/new 만(있던 글을 바꾸지 않음) {a.get("id")}')
        if a.get('h') not in HS: err.append(f'add 소제목 "{a.get("h")}"')
        if not a.get('ivp') or any(k not in keys for k in a['ivp']): err.append(f'add 에 "ivp":[대목 key] 없음 {a.get("id")}')
        for i, p in enumerate(a.get('p') or []):
            err += proseqa.check(p, f'add {a.get("id")} {a.get("h")} {i + 1}', b)
            if p.strip() and p.strip() in cardtext(a.get('id')): err.append(f'add 문단이 이미 카드에 있음 {a.get("id")}')
    n = {v: sum(1 for r in L if r.get('판정') == v) for v in ('넣음', '새 카드 후보', '넘김', '뺌')}
    print('대목', len(keys), n, '| 보탠 문단', sum(len(a.get('p') or []) for a in ADD))
else:
    S = {s['n']: s for s in pk['문장']}; L = rows('led'); CF = rows('cfix'); seen = set()
    OKSRC = ['웹', '켈러 원고', '설교 원고', 'IVP 쪽', '사전·원문', '본문']
    for r in L:
        n = r.get('n'); v = r.get('판정'); sent = r.get('sent', '')
        if n in S:
            seen.add(n)
            if sent != S[n]['sent']: err.append(f'led {n}: sent 가 꾸러미 글자와 다름')
        elif not (r.get('card') in ALL and sent and sent in cardtext(r['card'])): err.append(f'led {n}: 보탠 줄의 sent 가 카드에 없음')
        if v not in ('맞음', '고침', '뺌', '인용 아님'): err.append(f'led {n}: 판정 값 {v}'); continue
        cf = [x for x in CF if x.get('id') == r.get('card') and x.get('old') == sent]
        if v == '맞음' and cf: err.append(f'led {n}: 맞음인데 cfix 가 있음')
        if v == '뺌' and not any(x.get('new', None) == '' for x in cf): err.append(f'led {n}: 뺌인데 cfix(old=sent, new="") 없음')
        if v == '고침':
            new = r.get('new', '')
            if not new or new == sent: err.append(f'led {n}: 고침인데 new 없음·같음')
            if not any(x.get('new') == new for x in cf): err.append(f'led {n}: 고침인데 cfix(old=sent, new=new) 없음')
            err += proseqa.check(new, f'led {n} new', b)
        if v in ('맞음', '고침'):
            final = r.get('new') if v == '고침' else sent
            ev = r.get('근거') or []
            for nm in (S.get(n) or {}).get('이름') or []:
                if nm in final and not any(nm in (e.get('who') or '') for e in ev): err.append(f'led {n}: 문장에 남은 이름 "{nm}" 의 근거 줄 없음')
            for e in ev:
                if e.get('자료') not in OKSRC: err.append(f'led {n}: 근거 자료는 {OKSRC} 중 하나'); continue
                if e['자료'] == '웹' and not str(e.get('url', '')).startswith('http'): err.append(f'led {n}: 웹 근거에 url 없음({e.get("who")})')
                if len(e.get('orig') or '') < 12: err.append(f'led {n}: 근거 orig(원문 문장 그대로) 없음·짧음({e.get("who")})')
                if e['자료'] in ('켈러 원고', '설교 원고', 'IVP 쪽') and not e.get('where'): err.append(f'led {n}: 로컬 근거에 where(파일·줄 또는 쪽) 없음({e.get("who")})')
    for n in S:
        if n not in seen: err.append(f'문장 {n} 판정 줄 없음')
    for x in CF:
        if x.get('old') and x['old'] not in cardtext(x.get('id')): err.append(f'cfix old 가 카드에 없음 {x.get("id")} [{x["old"][:24]}…]')
        if re.search(r'\((?:문장|문단)[^()]*(?:삭제|지움|뺌)', x.get('new') or ''): err.append(f'cfix new 에 지시 글 {x.get("id")}')
    for s in rows('srcfix'):
        if not any(s.get('old', '') in str(y[0]) for y in (ALL.get(s.get('id')) or {}).get('src') or []): err.append(f'srcfix old 가 출처 칸에 없음 {s.get("id")} [{s.get("old", "")[:24]}…]')
        if re.search(r'요약해 읽음|직접 셈|Bible ?Hub|확인', s.get('new') or ''): err.append(f'srcfix new 에 작업 기록 {s.get("id")}')
    for s in rows('srcadd'):
        for x in s.get('add') or []:
            if not (isinstance(x, list) and len(x) == 2): err.append(f'srcadd 꼴 [글, 주소] 아님 {s.get("id")}'); continue
            if re.search(r'요약해 읽음|직접 셈|Bible ?Hub|확인', x[0]): err.append(f'srcadd 에 작업 기록 {s.get("id")} [{x[0][:24]}…]')
    n = {v: sum(1 for r in L if r.get('판정') == v) for v in ('맞음', '고침', '뺌', '인용 아님')}
    print('문장', len(S), n)
sys.path.insert(0, '/home/claude/renewal/notes7'); import srcqa; err += srcqa.check(sys.argv[1])   # 12-24 위키백과·안 펴 본 책 금지
for e in err: print('오류:', e)
for w in warn: print('주의:', w)
print(f'오류 {len(err)}')
