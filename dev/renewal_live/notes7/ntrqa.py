# 신약 '층 전부' 리뉴얼 검사. 사용: python3 notes7/ntrqa.py ntrNNN
import json, os, re, sys, glob
R = '/home/claude/renewal'; fid = sys.argv[1]
pk = json.load(open(f'{R}/notes7/nt/rpk/{fid}.json'))
NAMES = json.load(open(f'{R}/book_names.json'))
err = []


def rows(p):
    out = []
    if not os.path.exists(p): return out
    for i, l in enumerate(open(p)):
        if l.strip():
            try: out.append(json.loads(l))
            except Exception as e: err.append(f'{os.path.basename(os.path.dirname(p))}/{os.path.basename(p)} {i + 1}번째 줄 JSON 오류 {e}')
    return out


JARGON = re.compile(r'꾸러미|점검표|작업자|총괄|formfix|[a-z_]+\.py\b|우리 자료|이번 자료|요약 도구|target|SBLGNT|MorphGNT|STEPBible|Bible ?Hub|위키(?!백과에 정리된 내용이고)|블로그|사이트|(?<!책 본문은 )확인하지 못했|확인 못 했|이번에 (읽|확인)|읽은 (요약|주석|페이지|자료)|이 카드가 (읽|확인)|제 추론')
VAGUE = re.compile(r'분포|자리가 뜻|자리 자체가 (말|뜻)|쓰인 자리가 (말|뜻|보여)|놓인 자리가 뜻')
HAPSHO = re.compile(r'(습니다|입니다|합니다|십시오|습니까|ㅂ니까)[.?!\"”]')
FORM = re.compile(r'(?<![가-힣])(니팔|피엘|푸알|히필|호팔|히트파엘|칼 (완료|미완료)|미완료|와익톨|아오리스트|부정과거|과거완료|현재완료|중간태|수동태|가정법|희구법|명령법|직설법|현재 분사|분사|부정사)')


def prose(x, where, need_form=True):
    for p in [s.strip() for s in (x or '').split('\n\n') if s.strip()]:
        if len(p) > 230: err.append(f'230자 넘는 문단 {where} ({len(p)}자) [{p[:20]}…]')
        if HAPSHO.search(re.sub(r'[“‘][^”’]*[”’]', '', p)): err.append(f'합쇼체 {where} [{p[:20]}…]')
        m = JARGON.search(p)
        if m: err.append(f'작업 말·자료 이름 {where} [{m.group(0)}]')
        m = VAGUE.search(p)
        if m: err.append(f'뭉뚱그린 말 {where} [{m.group(0)}]')
        if need_form and FORM.search(p) and not re.search(r'꼴|뜻|그려|보는|그래서|라는|말해|나타내', p):
            err.append(f'형태 이름만 있고 풀이가 없는 문단 {where} [{p[:24]}…]')


# 본문 흉내: sub → rev (지금 배포본 바탕)
text = {}; notes = {}
for ch in pk['chapters']:
    for v in ch['verses']:
        k = (ch['b'], ch['c'], v['v']); text[k] = v['지금']; notes[k] = v['절 풀이']
SUB = rows(f'{R}/notes7/nt/sub/{fid}.jsonl'); REV = rows(f'{R}/notes7/nt/rev/{fid}.jsonl')
for kind, rs in (('sub', SUB), ('rev', REV)):
    for r in rs:
        k = (r.get('b'), r.get('c'), r.get('v'))
        if k not in text: err.append(f'{kind} 맡은 장 밖 {k}'); continue
        old, new = r.get('old') or '', r.get('new')
        if new is None or not old: err.append(f'{kind} old/new 없음 {k}'); continue
        if text[k].count(old) != 1: err.append(f'{kind} old 가 본문에 정확히 한 번 있지 않음 {k} [{old[:20]}]'); continue
        if kind == 'rev':
            for f in ('he', 'rd', 'gl', 'krv', 'why'):
                if not r.get(f): err.append(f'rev {f} 없음 {k}')
            if '개역' not in (r.get('why') or ''): err.append(f'rev why 에 개역 비교 없음 {k}')
            prose(r.get('why'), f'rev {k}')
        text[k] = text[k].replace(old, new)

# 절 풀이: 예전 것은 하나도 빠짐없이
VN = rows(f'{R}/notes7/nt/vn/{fid}.jsonl')
done = set()
for r in VN:
    k = (r.get('b'), r.get('c'), r.get('v'))
    if k not in notes: err.append(f'vn 맡은 장 밖 {k}'); continue
    cand = [n for n in notes[k] if (r.get('now') is not None and n.get('now') == r.get('now')) or (r.get('now') is None and n.get('번호') == r.get('번호'))]
    if not cand: err.append(f'vn 의 now/번호 로 찾을 풀이가 없음 {k} [{(r.get("now") or "")[:20]}]'); continue
    n = cand[0]; done.add((k, n['번호']))
    if r.get('drop'): continue
    st = r.get('set') or {}
    t = st.get('t', n.get('t'))
    m = st.get('m', n.get('m'))
    if not t: err.append(f'vn 풀이 글이 비어 있음 {k}'); continue
    where = f'절 풀이 {NAMES[k[0] - 1]} {k[1]}:{k[2]}'
    prose(t, where)
    if m in ('원어 수정', '개역과 달라진 곳') and '개역' not in t: err.append(f'{where} 개역 비교 없음')
    if m in ('원어 수정', '개역과 달라진 곳', '원어 해석') and len(t) < 110: err.append(f'{where} 풀이가 너무 짧음({len(t)}자)')
    nw = st.get('now', n.get('now'))
    if nw and nw not in text[k]: err.append(f'{where} now 가 (고친 뒤) 본문에 없음 [{nw[:20]}]')
    for a in st.get('alt', n.get('alt')) or []:
        if not a.get('r') or not a.get('g'): err.append(f'{where} 다른 해석 칸 빠짐')
        else: prose(a['g'], where + ' 다른 해석', need_form=False)
    if st.get('pick'): prose(st['pick'], where + ' 고른 까닭', need_form=False)
# 같은 풀이 글을 여러 절에 복사하지 않기(이 묶음 안 + 다른 묶음이 낸 것 + 배포본의 다른 장)
seen = {}
others = [r for p in glob.glob(f'{R}/notes7/nt/vn/*.jsonl') if not p.endswith(f'/{fid}.jsonl') for r in rows(p)]
for r in VN + others:
    t = ((r.get('set') or {}).get('t') or '').strip()
    if not t or r.get('drop'): continue
    k = (r.get('b'), r.get('c'), r.get('v'))
    if t in seen and seen[t] != k: err.append(f'같은 풀이 글이 두 절에 있음 {seen[t]} · {k} [{t[:20]}]')
    seen.setdefault(t, k)
for k, ns in notes.items():
    for n in ns:
        if os.path.exists(f'{R}/notes7/nt/tr/ntt{k[0]:02d}{k[1]:03d}.jsonl'): continue   # 12-26: 처음부터 새로 옮긴 장은 절 풀이가 이미 새 글
        if not n['이번 신약 작업에서 새로 씀'] and (k, n['번호']) not in done:
            err.append(f'예전 절 풀이를 처리하지 않음 {NAMES[k[0] - 1]} {k[1]}:{k[2]} #{n["번호"]} [{(n.get("t") or n.get("now") or "")[:20]}]')

# 장 머리
HD = {(r.get('b'), r.get('c')): r for r in rows(f'{R}/notes7/nt/head/{fid}.jsonl')}
for ch in pk['chapters']:
    if pk.get('부분') and pk['부분'] != 'a': continue   # 12-26 장을 나눠 쓸 때 머리는 a 가 맡음
    k = (ch['b'], ch['c']); h = dict(ch['장 머리']); h.update((HD.get(k) or {}).get('set') or {})
    alltext = re.sub(r'\s+', '', ' '.join(text[(ch['b'], ch['c'], v['v'])] for v in ch['verses'])) + (re.sub(r'\s+', '', ' '.join(json.load(open(f'{R}/app/bible/mz/{ch["b"]:02d}.json'))[ch['c'] - 1]['v'])) if pk.get('부분') else '')
    if not h.get('one') or re.sub(r'\s+', '', h['one']) not in alltext: err.append(f'장 머리 한 절(one)이 본문에 없음 {ch["book"]} {ch["c"]}장 [{(h.get("one") or "")[:20]}]')
    if not (h.get('q') or '').strip().endswith('?'): err.append(f'장 머리 물음(q)이 물음표로 끝나지 않음 {ch["c"]}장')
    for g in h.get('g') or []: prose(g, f'장 머리 이어짐 {ch["c"]}장', need_form=False)

# 대화 표시
for r in rows(f'{R}/notes7/nt/sp/{fid}.jsonl'):
    k = (r.get('b'), r.get('c'), r.get('v'))
    if k not in text: err.append(f'sp 맡은 장 밖 {k}'); continue
    nl = text[k].count('\n') + 1
    for e in r.get('sp') or []:
        if not isinstance(e, list) or len(e) < 4 or not (0 <= e[0] < nl): err.append(f'sp 꼴이 틀림 {k} {e}')

# 기록: 모든 절 + 머리 + 대화
lg = f'{R}/notes7/nt/log/{fid}.md'
if not os.path.exists(lg): err.append('기록(log) 없음')
else:
    L = open(lg).read()
    for (b, c, v) in text:
        if not re.search(rf'(^|\D){c}:{v}(\D|$)', L): err.append(f'기록에 없는 절 {NAMES[b - 1]} {c}:{v}'); break
    if L.count('머리') < len(pk['chapters']): err.append('기록에 장 머리 확인이 장마다 없음')
    if L.count('대화') < len(pk['chapters']): err.append('기록에 대화 표시 확인이 장마다 없음')

# cfix: 바탕 글에서 차례로 적용되는지(이전 묶음 cfix 포함)
PRE = {}
for f in glob.glob(f'{R}/notes7/ff/nt_pre/*.json'): PRE.update(json.load(open(f)))
mine = rows(f'{R}/notes7/nt/cfix/{fid}.jsonl')
DONE = json.load(open(f'{R}/notes7/ff/done.json'))
before = [r for p in sorted(glob.glob(f'{R}/notes7/cardfix2/*.jsonl')) for r in rows(p)] + [r for b in DONE if b.startswith('nt') for r in rows(f'{R}/notes7/nt/cfix/{b}.jsonl')]
ids = {r.get('id') for r in mine}
cur = {i: json.dumps(PRE.get(i), ensure_ascii=False) for i in ids}
for r in before:
    if r.get('id') in cur:
        o = json.dumps(r['old'], ensure_ascii=False)[1:-1]
        if o in cur[r['id']]: cur[r['id']] = cur[r['id']].replace(o, json.dumps(r['new'], ensure_ascii=False)[1:-1], 1)
for r in mine:
    i = r.get('id')
    if not (i and r.get('old') and 'new' in r): err.append(f'cfix 칸 빠짐 {i}'); continue
    if PRE.get(i) is None: err.append(f'cfix 바탕 카드 없음 {i}'); continue
    o = json.dumps(r['old'], ensure_ascii=False)[1:-1]
    if o not in cur[i]: err.append(f'cfix old 가 (앞 cfix 적용 뒤) 바탕 글에 없음 {i} [{r["old"][:20]}]'); continue
    cur[i] = cur[i].replace(o, json.dumps(r['new'], ensure_ascii=False)[1:-1], 1)
    prose(r['new'], f'cfix {i}', need_form=False)

# 새 카드·연결
for r in rows(f'{R}/notes7/nt/new/{fid}.jsonl'):
    k = (r.get('b'), r.get('c'), r.get('v'))
    if k not in text: err.append(f'new 맡은 장 밖 {k}'); continue
    if not r.get('term') or r['term'] not in text[k]: err.append(f'new term 이 본문에 없음 {k} [{r.get("term")}]')
    if r.get('link'):
        prose(r.get('why') or '', f'연결 {k}', need_form=False); continue
    c = r.get('card') or {}
    for f in ('k', 't', 's', 'bl', 'src'):
        if not c.get(f) and not (f == 'bl' and not c.get('tm')): err.append(f'새 카드 {f} 없음 {k}')
    for bl in c.get('bl') or []:
        for it in bl.get('it') or []:
            for p in it.get('p') or []: prose(p, f'새 카드 {k}')

# JSON 이 깨지지 않았는지(작업자가 직접 고친 파일)
for p in glob.glob(f'{R}/notes7/formfix/*.jsonl') + glob.glob(f'{R}/notes7/nt/new/*.jsonl'):
    rows(p)

print(json.dumps({'절': len(text), '절 풀이 다시 씀': len(VN), '예전 풀이': sum(1 for ns in notes.values() for n in ns if not n['이번 신약 작업에서 새로 씀']),
                  'rev': len(REV), 'sub': len(SUB), '머리': len(HD), 'cfix': len(mine)}, ensure_ascii=False))
print('오류', len(err)); [print(' -', e) for e in err[:60]]
