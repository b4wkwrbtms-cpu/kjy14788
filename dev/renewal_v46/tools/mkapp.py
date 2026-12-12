import re
# v46 앱 데이터 만들기
#  bible/mz/NN.json  : 20대 말투 본문(v45) + 원어 교정 반영
#  bible/lin.json    : 계보 이름(빨간 밑줄, 구약)
#  bible/x/NN.json   : 장 제목·안내, 대화 이름표, 해설 링크, 절 원어 메모, 접기(이야기 흐름) — 창세기~열왕기하
#  bible/nt/NN.json  : 그 권에서 쓰는 해설 카드
#  bible/he/NN.json  : 히브리어 본문(원어 메모를 열 때만 불러옴)
import json, os, re, shutil, sys, glob, ast, collections, difflib
R0 = '/home/claude/renewal'
REPO = '/home/claude/b4wkwrbtms-cpu/kjy14788'
APP = os.environ.get('MKAPP_OUT', f'{R0}/app')   # 12-12: 작업자가 도는 동안 빌드할 때는 MKAPP_OUT 으로 따로 지은 뒤 바꿔 끼운다(tools/buildsafe.sh)
KRV = f'{REPO}/bible/krv'
BOUT = '/home/claude/bw/bout'   # 10-18 원어 대조까지 끝난 66권 본문
B46 = f'{R0}/bout46'
P = json.load(open(f'{R0}/payload.json'))
RM = json.load(open(f'{R0}/reading-model-v17.json'))
EP = json.load(open(f'{R0}/episode-model-v18.json'))
BR = json.load(open(f'{R0}/bridge-notes-v19.json'))
U = json.load(open(f'{R0}/ex/units.json'))
NR = json.load(open(f'{R0}/ex/notes_raw.json'))
TONE = json.load(open(f'{R0}/ex/tone_out.json')) if os.path.exists(f'{R0}/ex/tone_out.json') else {}
BOOKS = [('genesis', 1, '', 'verses'), ('exodus', 2, 'E', 'exodus'), ('leviticus', 3, 'L', 'leviticus'), ('numbers', 4, 'N', 'numbers'),
         ('deuteronomy', 5, 'D', 'deuteronomy'), ('joshua', 6, 'J', 'joshua'), ('judges', 7, 'G', 'judges'), ('ruth', 8, 'R', 'ruth'),
         ('samuel1', 9, 'A', 'samuel1'), ('samuel2', 10, 'B', 'samuel2'), ('kings1', 11, 'C', 'kings1'), ('kings2', 12, 'F', 'kings2')]
KEY2B = {k: b for k, b, _, _ in BOOKS}
LET2B = {l: b for _, b, l, _ in BOOKS}
NAME_REVERT = set()   # 이름 표기 교정은 되돌림(개역한글 인명·지명 표기 유지) → 메모로

def refparse(ref):
    m = re.match(r'^([A-Z]?)(\d+):(\d+)$', ref)
    return (LET2B[m.group(1)], int(m.group(2)), int(m.group(3))) if m else None

# ---------- 1) 원어 교정 + 메모 ----------
fixes = {}; memos = collections.defaultdict(list); reverted = []
for f in sorted(glob.glob(f'{R0}/corr/out/*.jsonl')):
    ins = [json.loads(l) for l in open(f.replace('/out/', '/in/'))]
    for a, l in zip(ins, open(f)):
        o = json.loads(l); key = (o['b'], o['c'], o['v'])
        for m in o.get('memo') or []:
            if m.get('t'): memos[key].append({'he': m.get('he', ''), 'rd': m.get('rd', ''), 'm': m.get('m', ''), 't': m['t']})
        if o.get('fix') and a.get('mz'):
            why = o.get('why') or ''
            tk = lambda s: re.findall(r'[가-힣A-Za-z0-9]+|[^\s가-힣A-Za-z0-9]', s)
            ta, tb = tk(a['mz']), tk(o['fix'])
            chs = [(' '.join(ta[i1:i2]), ' '.join(tb[j1:j2])) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb).get_opcodes() if op != 'equal']
            if len(chs) == 1 and all(chs[0]) and len(chs[0][0]) <= 6 and len(chs[0][1]) <= 6 and re.search(r'(이름|표기|지명)', why):
                # 개역 표기를 따른 이름이면 되돌림
                reverted.append((key, why))
                he = re.findall(r'[֐-׿][֐-׿ְ-ׇ־]*', why)
                memos[key].append({'he': he[0] if he else '', 'rd': '', 'm': '이름 표기', 't': '본문 이름은 개역한글 표기를 따랐어요. 원어 표기는 이렇게 달라요: ' + re.sub(r'\s+', ' ', why).rstrip('.') + '.'})
                continue
            fixes[key] = (a['mz'], o['fix'])
print('fixes', len(fixes), 'reverted names', len(reverted), 'memo verses', len(memos))

# ---------- 2) 교정 반영한 bout 사본 ----------
if os.path.exists(B46): shutil.rmtree(B46)
shutil.copytree(BOUT, B46)
applied = 0
skipped = []
for (b, c, v), (base, t) in fixes.items():
    p = f'{B46}/{b:02d}/{c:03d}.json'
    j = json.load(open(p)); assert v - 1 < len(j['v'])
    if j['v'][v - 1] != base: skipped.append((b, c, v)); continue   # 그 뒤 본문이 바뀐 절은 건드리지 않음
    j['v'][v - 1] = t; applied += 1
    json.dump(j, open(p, 'w'), ensure_ascii=False)
print('applied', applied, 'skipped(changed since)', skipped)

# ---------- 2c) 11-03 전면 검토 교정 (rev/out/*.jsonl: 틀린 낱말·원어·문맥·줄 나눔·소제목) — 검토 당시 본문(was)이 그대로일 때만 덮음 ----------
rv_applied = rv_skipped = rv_h = 0
for f in sorted(glob.glob(f'{R0}/rev/out/*.jsonl')):
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l)
        except Exception: rv_skipped += 1; continue
        b, c = int(o.get('b', 0)), int(o.get('c', 0)); p = f'{B46}/{b:02d}/{c:03d}.json'
        if not os.path.exists(p): rv_skipped += 1; continue
        j = json.load(open(p))
        if o.get('h') is not None and isinstance(o['h'], list) and not o.get('v'):
            j['h'] = [[int(x[0]), str(x[1])] for x in o['h'] if x and str(x[1]).strip()]; rv_h += 1
        else:
            v = int(o.get('v', 0)); t = o.get('fix')
            if not (1 <= v <= len(j['v'])) or not isinstance(t, str) or not t.strip() or '"' in t: rv_skipped += 1; continue
            if o.get('was') is not None and j['v'][v - 1] != o['was']: rv_skipped += 1; continue
            if j['v'][v - 1] == t: continue
            j['v'][v - 1] = t; rv_applied += 1
        json.dump(j, open(p, 'w'), ensure_ascii=False)
print('review fixes applied', rv_applied, 'headings', rv_h, 'skipped', rv_skipped)

# ---------- 2d) 11-06 해설 카드 tq 제안 원어 검증 반영 (tqfix/out/*.jsonl) — 고친 절마다 '개역한글 → 원어 → 고친 표현' 메모 ----------
tq_ap = tq_already = tq_bad = 0; tq_log = []
for f in sorted(glob.glob(f'{R0}/tqfix/out/*.jsonl')):
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l)
        except Exception: tq_bad += 1; continue
        if o.get('act') == 'head':
            p = f'{B46}/{int(o["b"]):02d}/{int(o["c"]):03d}.json'; j = json.load(open(p))
            j['h'] = [[x[0], x[1].replace(o['old'], o['new'])] for x in j.get('h', [])]; json.dump(j, open(p, 'w'), ensure_ascii=False); continue
        if o.get('act') not in ('fix', 'done'): continue
        try: b, c, v = int(o['b']), int(o['c']), int(o['v'])
        except Exception: tq_bad += 1; continue
        old, new = o.get('old') or '', o.get('new') or ''
        p = f'{B46}/{b:02d}/{c:03d}.json'
        if not new or not os.path.exists(p) or '"' in new: tq_bad += 1; tq_log.append(['bad', o]); continue
        j = json.load(open(p))
        if not (1 <= v <= len(j['v'])): tq_bad += 1; tq_log.append(['bad', o]); continue
        t = j['v'][v - 1]
        if o['act'] == 'fix' and old and t.count(old) == 1 and new not in t.replace(old, ''):
            j['v'][v - 1] = t.replace(old, new); json.dump(j, open(p, 'w'), ensure_ascii=False); tq_ap += 1
        elif new in t: tq_already += 1
        else: tq_bad += 1; tq_log.append(['nomatch', o]); continue
        if any(m.get('fx') and m.get('now') == new.replace('\n', ' ') for m in memos[(b, c, v)]): continue
        memos[(b, c, v)].append({'he': o.get('he', ''), 'rd': o.get('rd', ''), 'm': '원어 수정', 'fx': 1,
            'krv': o.get('krv', ''), 'gl': o.get('gl', ''), 'was': old.replace('\n', ' '), 'now': new.replace('\n', ' '), 't': o.get('why', ''), 'alt': o.get('alt') or [], 'pick': o.get('pick', '')})
        tq_log.append(['ok', o])
json.dump(tq_log, open(f'{R0}/tqfix/applied.json', 'w'), ensure_ascii=False, indent=0)
# 원어로 가능한 해석(alt_out): fix 메모에 alt·pick 붙이기 + 그대로 둔 절의 해석 메모(ix)
ALT = {}
for f in sorted(glob.glob(f'{R0}/tqfix/alt_out/*.jsonl')):
    for l in open(f):
        try: o = json.loads(l)
        except Exception: continue
        try: key = (int(o['b']), int(o['c']), int(o['v']))
        except Exception: continue
        if o.get('kind') == 'fix': ALT[key + ((o.get('new') or '').replace('\n', ' '),)] = o
        elif o.get('kind') == 'note' and o.get('alt'):
            if any(m.get('ix') and m.get('he') == o.get('he') for m in memos[key]): continue
            memos[key].append({'he': o.get('he', ''), 'rd': o.get('rd', ''), 'm': '원어 해석', 'ix': 1, 'gl': o.get('gl', ''), 'krv': o.get('krv', ''),
                'now': o.get('now', ''), 'alt': o['alt'], 'pick': o.get('pick', ''), 't': ''})
nalt = 0
for key, ms in memos.items():
    for m in ms:
        if m.get('fx'):
            o = ALT.get(key + (m['now'],))
            if o is None:   # tqfix/out 줄 안에 alt가 들어 있는 경우(q9 이후)
                continue
            m['alt'] = o.get('alt') or []; m['pick'] = o.get('pick', ''); nalt += 1
print('alt merged', nalt, 'note memos', sum(1 for ms in memos.values() for m in ms if m.get('ix')))
print('tq fixes applied', tq_ap, 'already', tq_already, 'bad/nomatch', tq_bad)

# ---------- 2e) 11-19 2차 전면 검토(rev2/out: 말투·어감·중복·오류·오타) — 검토 당시 본문(was)이 그대로일 때만 덮음 ----------
r2_ap = r2_sk = r2_h = 0
for f in sorted(glob.glob(f'{R0}/rev2/out/*.jsonl')):
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l); b, c = int(o.get('b', 0)), int(o.get('c', 0))
        except Exception: r2_sk += 1; continue
        p = f'{B46}/{b:02d}/{c:03d}.json'
        if not os.path.exists(p): r2_sk += 1; continue
        j = json.load(open(p))
        if o.get('h') is not None and isinstance(o['h'], list) and not o.get('v'):
            j['h'] = [[int(x[0]), str(x[1])] for x in o['h'] if x and str(x[1]).strip()]; r2_h += 1
        else:
            try: v = int(o.get('v', 0))
            except Exception: r2_sk += 1; continue
            t2 = o.get('fix')
            if not (1 <= v <= len(j['v'])) or not isinstance(t2, str) or not t2.strip() or '"' in t2: r2_sk += 1; continue
            if j['v'][v - 1] == t2: continue
            if j['v'][v - 1] != o.get('was'): r2_sk += 1; continue
            j['v'][v - 1] = t2; r2_ap += 1
        json.dump(j, open(p, 'w'), ensure_ascii=False)
print('2차 검토 반영', r2_ap, '소제목', r2_h, '건너뜀', r2_sk)
# ---------- 2f) 11-19 낱말 통일(tqfix2/out: old→new 부분 바꿈, 한 절에 여러 번 나오면 모두) + 표기 일괄 ----------
u_ap = u_sk = 0
for f in sorted(glob.glob(f'{R0}/tqfix2/out/*.jsonl')):
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l); b, c, v = int(o['b']), int(o['c']), int(o['v']); old, new = o['old'], o['new']
        except Exception: u_sk += 1; continue
        p = f'{B46}/{b:02d}/{c:03d}.json'
        if not os.path.exists(p) or not old or '"' in new: u_sk += 1; continue
        j = json.load(open(p))
        if o.get('head'):
            j['h'] = [[x[0], x[1].replace(old, new)] for x in j.get('h', [])]; json.dump(j, open(p, 'w'), ensure_ascii=False); continue
        if not (1 <= v <= len(j['v'])) or old not in j['v'][v - 1]:
            u_sk += 1; continue
        j['v'][v - 1] = j['v'][v - 1].replace(old, new); u_ap += 1
        json.dump(j, open(p, 'w'), ensure_ascii=False)
GLOBAL = [('유프라테스', '유브라데')]
g_n = 0
for p in glob.glob(f'{B46}/*/*.json'):
    s = open(p).read(); s2 = s
    for a, b_ in GLOBAL: s2 = s2.replace(a, b_)
    if s2 != s: open(p, 'w').write(s2); g_n += 1
print('낱말 통일 반영', u_ap, '건너뜀', u_sk, '표기 일괄 바꾼 장', g_n)
# ---------- 2g) 11-20 3차 검토(rev3/out: 글 흐름 — 매달린 문장·번역투·토막·연결·지시어) — 검토 당시 본문(was)이 그대로일 때만 덮음 ----------
r3_ap = r3_sk = r3_h = 0
for f in sorted(glob.glob(f'{R0}/rev3/out/*.jsonl')):
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l); b, c = int(o.get('b', 0)), int(o.get('c', 0))
        except Exception: r3_sk += 1; continue
        p = f'{B46}/{b:02d}/{c:03d}.json'
        if not os.path.exists(p): r3_sk += 1; continue
        j = json.load(open(p))
        if o.get('h') is not None and isinstance(o['h'], list) and not o.get('v'):
            j['h'] = [[int(x[0]), str(x[1])] for x in o['h'] if x and str(x[1]).strip()]; r3_h += 1
        else:
            try: v = int(o.get('v', 0))
            except Exception: r3_sk += 1; continue
            t2 = o.get('fix')
            if not (1 <= v <= len(j['v'])) or not isinstance(t2, str) or not t2.strip() or '"' in t2: r3_sk += 1; continue
            if j['v'][v - 1] == t2: continue
            if j['v'][v - 1] != o.get('was'): r3_sk += 1; continue
            j['v'][v - 1] = t2; r3_ap += 1
        json.dump(j, open(p, 'w'), ensure_ascii=False)
print('3차 흐름 검토 반영', r3_ap, '소제목', r3_h, '건너뜀', r3_sk)
# ---------- 2h) 11-24 4차 검토(rev4/out: 원어 결 살리기 — 문화어·뭉갠 낱말·끊긴 핵심어 고리·무게) — 검토 당시 본문(was)이 그대로일 때만 덮음 ----------
r4_ap = r4_sk = r4_h = r4_m = 0
for f in sorted(glob.glob(f'{R0}/rev4/out/*.jsonl')):
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l); b, c = int(o.get('b', 0)), int(o.get('c', 0))
        except Exception: r4_sk += 1; continue
        p = f'{B46}/{b:02d}/{c:03d}.json'
        if not os.path.exists(p): r4_sk += 1; continue
        j = json.load(open(p))
        if o.get('h') is not None and isinstance(o['h'], list) and not o.get('v'):
            j['h'] = [[int(x[0]), str(x[1])] for x in o['h'] if x and str(x[1]).strip()]; r4_h += 1
        else:
            try: v = int(o.get('v', 0))
            except Exception: r4_sk += 1; continue
            t2 = o.get('fix')
            if not (1 <= v <= len(j['v'])) or not isinstance(t2, str) or not t2.strip() or '"' in t2: r4_sk += 1; continue
            if j['v'][v - 1] == t2: continue
            if j['v'][v - 1] != o.get('was'): r4_sk += 1; continue
            j['v'][v - 1] = t2; r4_ap += 1
            if o.get('old') and o.get('new'):
                memos[(b, c, v)].append({'he': o.get('he', ''), 'rd': o.get('rd', ''), 'm': '사본 차이' if o.get('ms') else '원어 수정', 'fx': 0 if o.get('ms') else 1, 'krv': o.get('krv', ''), 'gl': o.get('gl', ''),
                    'was': o['old'].replace('\n', ' '), 'now': o['new'].replace('\n', ' '), 't': re.sub(r'^(문화어|뭉갬|고리|무게|장면):\s*', '', o.get('why', '')), 'alt': [], 'pick': ''}); r4_m += 1
        json.dump(j, open(p, 'w'), ensure_ascii=False)
print('4차 원어 결 검토 반영', r4_ap, '흔적 메모', r4_m, '소제목', r4_h, '건너뜀', r4_sk)
# ---------- 2h2) 12-06 전권 훑기 괄호 풀이(notes7/gloss): 낯선 말 뒤에 짧은 풀이를 괄호로 붙인다(이미 붙었으면 건너뜀) ----------
g7_ap = g7_sk = 0
for f in [f_ for f_ in sorted(glob.glob(f'{R0}/notes7/gloss/*.jsonl')) if os.path.basename(f_)[:-6] in set(json.load(open(f'{R0}/notes7/done.json')))]:
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l); b, c, v = int(o['b']), int(o['c']), int(o['v']); tm = o['term'].strip(); gl = o['gloss'].strip()
        except Exception: g7_sk += 1; continue
        p = f'{B46}/{b:02d}/{c:03d}.json'
        if not os.path.exists(p) or not tm or not gl or len(gl) > 24 or '(' in gl or '"' in gl: g7_sk += 1; continue
        j = json.load(open(p))
        if not (1 <= v <= len(j['v'])): g7_sk += 1; continue
        t = j['v'][v - 1]; i = t.find(tm)
        if i < 0: g7_sk += 1; continue
        if t[i + len(tm):i + len(tm) + 1] == '(' or f'({gl})' in t: continue
        j['v'][v - 1] = t[:i + len(tm)] + f'({gl})' + t[i + len(tm):]; g7_ap += 1
        json.dump(j, open(p, 'w'), ensure_ascii=False)
print('전권 훑기 괄호 풀이 반영', g7_ap, '건너뜀', g7_sk)
# ---------- 2h3) 전권 훑기 낱말 고침(notes7/subfix.jsonl): 절 안의 한 낱말만 바꿈(괄호 풀이가 낀 절도 됨) ----------
s7_ap = s7_sk = 0
if os.path.exists(f'{R0}/notes7/subfix.jsonl'):
    for l in open(f'{R0}/notes7/subfix.jsonl'):
        l = l.strip()
        if not l: continue
        o = json.loads(l); p = f"{B46}/{int(o['b']):02d}/{int(o['c']):03d}.json"; j = json.load(open(p)); t = j['v'][int(o['v']) - 1]
        if o['new'] in t and o['old'] not in t: continue
        if t.count(o['old']) != 1: s7_sk += 1; continue
        j['v'][int(o['v']) - 1] = t.replace(o['old'], o['new']); s7_ap += 1; json.dump(j, open(p, 'w'), ensure_ascii=False)
print('전권 훑기 낱말 고침', s7_ap, '건너뜀', s7_sk)
# ---------- 2i) 11-24 개역한글과 달라진 곳 표시(rev4/marks) — 본문은 그대로, 절 번호 ✎ 메모만 ----------
mk_n = mk_sk = 0
for f in sorted(glob.glob(f'{R0}/rev4/marks/*.jsonl')):
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l); b, c, v = int(o['b']), int(o['c']), int(o['v'])
        except Exception: mk_sk += 1; continue
        p = f'{B46}/{b:02d}/{c:03d}.json'
        if not os.path.exists(p): mk_sk += 1; continue
        j = json.load(open(p)); now = (o.get('now') or '').strip(); krv = (o.get('krv') or '').strip()
        if not (1 <= v <= len(j['v'])) or not now or not krv or now.replace('\n', ' ') not in j['v'][v - 1].replace('\n', ' '): mk_sk += 1; continue
        if any(m.get('fx') and (m.get('now') == now or (o.get('he') and m.get('he') == o.get('he'))) for m in memos[(b, c, v)]): continue
        memos[(b, c, v)].append({'he': o.get('he', ''), 'rd': o.get('rd', ''), 'm': '개역과 달라진 곳', 'fx': 1, 'mk': 1, 'krv': krv, 'gl': o.get('gl', ''),
            'was': '', 'now': now.replace('\n', ' '), 't': o.get('why', ''), 'alt': [], 'pick': ''}); mk_n += 1
print('개역과 달라진 곳 표시', mk_n, '건너뜀', mk_sk)
# ---------- 2k) 11-29 소제목을 고친 본문 낱말에 맞춤 ----------
HFIX = [(1,32,'동틀 때까지 씨름','동틀 때까지 맞붙어 싸우다'),(2,39,'속옷과 거룩한 패','긴 속옷과 거룩한 패'),(4,14,'언제까지 나를 무시하나','언제까지 나를 업신여기나'),
 (4,24,'손뼉을 친 발락','손바닥을 맞부딪친 발락'),(6,7,'멸하기로 바친 물건','진멸할 물건'),(10,2,'노루처럼 빠른 아사헬','가젤처럼 빠른 아사헬'),(10,3,'상여를 따라간 왕','들것을 따라간 왕'),
 (10,7,'백향목 궁과 휘장','백향목 집과 휘장'),(10,16,'아히도벨의 계략','아히도벨의 조언'),(10,17,'후새의 계략','후새의 조언'),(19,34,'언제나 찬양할 거야','언제나 송축할 거야'),
 (19,145,'날마다 찬양할게요','날마다 송축할게요'),(23,51,'진노의 잔','분노의 잔'),(23,57,'무당의 자식들아','점치는 여자의 자식들아'),(23,64,'하늘을 가르고 내려오세요','하늘을 찢고 내려오세요'),
 (24,23,'여호와의 엄중한 말씀','여호와의 무거운 말씀'),(26,24,'녹슨 가마','녹슨 가마솥'),(27,2,'조각상과 그 해석','신상과 그 해석'),(27,11,'비열한 자','멸시받는 자'),
 (30,1,'시온에서 울부짖으신다','시온에서 으르렁거리신다'),(38,3,'더러운 옷을 벗겨라','오물 묻은 옷을 벗겨라'),(40,2,'동쪽에서 온 박사들','동쪽에서 온 현자들'),(40,5,'복 받은 사람들','복 있는 사람들'),
 (40,11,'큰일 난 도시들','화가 있는 도시들'),(40,23,'너희는 큰일 났다','너희에게 화가 있다'),(41,1,'하늘이 갈라지다','하늘이 찢어지다'),(42,10,'고라신아, 큰일 났다','고라신아, 화가 있다'),
 (43,4,'밭이 희어졌다','밭이 하얗게 익었다'),(43,11,'예수님이 우셨다','예수님이 눈물을 흘리셨다'),(43,19,'가시 면류관','가시관'),(44,12,'왕복을 입은 헤롯','왕의 옷을 입은 헤롯'),
 (44,19,'두란노 서원','두란노 강당'),(45,8,'성령의 탄식','성령의 신음'),(46,1,'보잘것없는 이들을 고르시다','보잘것없는 이들을 택하시다'),(46,6,'음란한 짓을 피하라','음란한 짓에서 달아나라'),
 (47,7,'마음을 열어 주세요','마음에 자리를 내어 주세요'),(47,11,'광주리를 타고','광주리에 담겨'),(60,2,'나그네와 떠돌이','더부살이하는 사람과 나그네'),(61,3,'하루가 1,000년 같고','하루가 천 년 같고'),
 (66,7,'흰 두루마기를 입은 사람들','흰 긴 옷을 입은 사람들'),
 (6,1,'사흘 안에 건넌다','사흘 뒤면 건넌다'),(6,18,'언제까지 미룰 거냐','언제까지 손 놓고 있을 거냐'),(7,4,'기손 강으로','기손 시내로'),(9,12,'내가 누구 것을 빼앗았느냐','내가 누구 것을 가져갔느냐')]
hf_n = 0
for (b, c, old, new) in HFIX:
    p = f'{B46}/{b:02d}/{c:03d}.json'; j = json.load(open(p)); h2 = [[x[0], new if x[1] == old else x[1]] for x in j.get('h', [])]
    if h2 != j.get('h', []): j['h'] = h2; json.dump(j, open(p, 'w'), ensure_ascii=False); hf_n += 1
print('소제목 맞춤', hf_n, '/', len(HFIX))
# ---------- 3) 앱 폴더 + mz + lin ----------
os.makedirs(f'{APP}/bible/mz', exist_ok=True)
MZ = {}
done = 0
for b in range(1, 67):
    krv = json.load(open(f'{KRV}/{b:02d}.json'))
    arr = []
    for c in range(1, len(krv) + 1):
        p = f'{B46}/{b:02d}/{c:03d}.json'
        if os.path.exists(p):
            j = json.load(open(p)); assert len(j['v']) == len(krv[c - 1]), (b, c)
            arr.append({'h': j.get('h', []), 'v': j['v']}); done += 1
        else: arr.append(None)
    MZ[b] = arr
    if any(arr): json.dump(arr, open(f'{APP}/bible/mz/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('mz chapters', done)
sys.path.insert(0, f'{REPO}/dev'); sys.path.insert(0, '/home/claude/wip/dev')
import lineage
lineage.KRV = KRV; lineage.OUT = f'{APP}/bible/lin.json'
cwd = os.getcwd(); os.chdir(R0)
lineage.build(src=B46)
os.chdir(cwd)

# ---------- 4) 절별 이름표·링크 (그쪽) ----------
SP = collections.defaultdict(list); LN = collections.defaultdict(list)
for ref, frag, d in U['units']:
    k = refparse(ref)
    if not k: continue
    SP[k] += d['sp']
    for x in d['ln']:
        if x['id'] and not any(y[0] == x['id'] for y in LN[k]): LN[k].append([x['id'], x['k'], x['t']])

PART = ["이라고", "이라", "이었", "이고", "이며", "이요", "이니", "이에", "이지", "이시", "이신", "이셨", "이야", "이랑", "이네", "이여", "이다", "에게", "에서", "한테", "처럼", "보다", "부터", "까지", "으로", "하고", "조차", "마저",
        "이", "가", "은", "는", "을", "를", "의", "에", "께", "과", "와", "도", "만", "아", "야", "여", "님", "라", "랑", "로", "였", "뿐", "씨", "네", "다", "요", "왕", "성", "들"]
isHan = lambda ch: bool(ch) and '가' <= ch <= '힣'
def findterm(text, term):
    if not term: return -1
    i = text.find(term)
    while i >= 0:
        j = i + len(term); before = text[i - 1] if i > 0 else ''; rest = text[j:j + 3]
        if not isHan(before) and (not isHan(text[j:j + 1]) or any(rest.startswith(p) for p in PART)): return i
        i = text.find(term, j)
    return -1
def clean_title(t): return re.sub(r'\(.*?\)|\s*·.*$', '', t or '').strip()

def quote_lines(lines):
    return [i for i, x in enumerate(lines) if '“' in x]

# ---------- 5) 장 머리말 ----------
def heads_for(book, let, c):
    h = U['heads'].get(f'{book}|{let}{c}') or U['heads'].get(f'{book}|{c}') or {}
    title = h.get('title', ''); guide = list(h.get('guide') or [])
    alt = {'numbers': ('numbers_titles', 'numbers_guides'), 'deuteronomy': ('deuteronomy_titles', 'deuteronomy_guides'), 'joshua': ('joshua_titles', 'joshua_guides'),
           'judges': ('judges_titles', None), 'ruth': ('ruth_titles', None), 'leviticus': (None, 'leviticus_guides')}.get(book)
    if alt:
        if not title and alt[0] and c - 1 < len(P[alt[0]]): title = P[alt[0]][c - 1]
        if not guide and alt[1] and c - 1 < len(P[alt[1]]): guide = [P[alt[1]][c - 1]]
    if book == 'exodus' and not title: title = P['exodus_guides']['titles'][c - 1]
    if book == 'genesis' and not title: title = (P['reader_guides'].get(str(c)) or {}).get('title', '')
    guide = [g for g in guide if g and '절 · 전체' not in g]
    return title, guide

# ---------- 6) 접기 ----------
seg_ep = {}
for e in EP['episodes']:
    for s in e['segments']: seg_ep[s] = e
SEGS = collections.defaultdict(list)
for s in RM['segments']:
    SEGS[(KEY2B[s['book']], int(s['chapter']))].append(s)
CAT = RM['categories']
def ep_start_chapter(e):
    return int(str(e['start']).split(':')[0].lstrip('ABCDEFGJLNR')) if e.get('start') else None

# ---------- 7) 권별 x 파일 ----------
os.makedirs(f'{APP}/bible/x', exist_ok=True); os.makedirs(f'{APP}/bible/he', exist_ok=True); os.makedirs(f'{APP}/bible/nt', exist_ok=True)
stats = collections.Counter(); used_notes = collections.defaultdict(set)
for book, b, let, pkey in BOOKS:
    krv = json.load(open(f'{KRV}/{b:02d}.json'))
    X = {}
    he = [[''] * len(ch) for ch in krv]
    for v in P[pkey]:
        c, n = int(v['chapter']), int(v['verse'])
        if c - 1 < len(he) and n - 1 < len(he[c - 1]): he[c - 1][n - 1] = v.get('hebrew', '') or ''
    json.dump(he, open(f'{APP}/bible/he/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    for c in range(1, len(krv) + 1):
        ch = MZ[b][c - 1]
        title, guide = heads_for(book, let, c)
        cx = {}
        if title: cx['t'] = title
        if guide: cx['g'] = guide
        sp = {}; ln = {}; un = []; vn = {}
        for n in range(1, len(krv[c - 1]) + 1):
            k = (b, c, n)
            if k in memos: vn[str(n)] = memos[k]; stats['vn'] += len(memos[k])
            if not ch: continue
            text = ch['v'][n - 1]; lines = text.split('\n'); flat = text.replace('\n', ' ')
            # 이름표
            theirs = [s for s in SP.get(k, []) if s.get('s')]
            ql = quote_lines(lines)
            nq = sum(x.count('“') for x in lines)
            labs = []
            if theirs and ql:
                if nq == len(theirs) and len(ql) == nq:
                    labs = [[li, s['s'], s['r'], s['k'], s['kt']] for li, s in zip(ql, theirs)]; stats['sp_exact'] += len(labs)
                else:
                    pool = list(theirs)
                    for li in ql:
                        prev = ' '.join(lines[max(0, li - 2):li]) + ' ' + lines[li].split('“')[0]
                        hit = next((s for s in pool if s['s'] and s['s'] in prev), None)
                        if not hit and len({s['s'] for s in pool}) == 1 and pool: hit = pool[0]
                        if hit:
                            labs.append([li, hit['s'], hit['r'], hit['k'], hit['kt']]); pool.remove(hit); stats['sp_heur'] += 1
                        else: stats['sp_miss'] += 1
            if labs: sp[str(n)] = labs
            # 해설 링크
            for nid, kind, term in LN.get(k, []):
                if nid not in NR: continue
                cand = [term, clean_title(NR[nid]['title'])]
                hit = next((t for t in cand if t and findterm(flat, t) >= 0), None)
                if hit:
                    ln.setdefault(str(n), []).append([nid, hit, kind]); stats['ln_hit'] += 1
                else:
                    if not any(u[0] == nid for u in un): un.append([nid, kind])
                    stats['ln_miss'] += 1
                used_notes[b].add(nid)
        if sp: cx['sp'] = sp
        if ln: cx['ln'] = ln
        if un: cx['un'] = un
        if vn: cx['vn'] = vn
        # 접기
        groups = []
        for s in sorted(SEGS.get((b, c), []), key=lambda s: s['start']):
            if s['story'] != 'fold': continue
            e = seg_ep.get(s['id'])
            if groups and groups[-1]['ep'] == (e['id'] if e else None) and groups[-1]['e'] + 1 >= s['start']:
                groups[-1]['e'] = max(groups[-1]['e'], s['end']); continue
            groups.append({'s': s['start'], 'e': s['end'], 'cat': s['category'], 'ep': e['id'] if e else None, 'title': (e['title'] if e else s['title']), 'st': s['title']})
        fl = []
        for g in groups:
            e = next((x for x in EP['episodes'] if x['id'] == g['ep']), None)
            br = BR.get(g['ep']) if g['ep'] else None
            first = e and ep_start_chapter(e) == c
            lines3 = (br.get('lines') if first else br.get('previous_lines')) if br else []
            labels = br.get('labels') if br else []
            fl.append([g['s'], g['e'], CAT.get(g['cat'], g['cat']), g['title'] or g['st'], lines3 or [], labels or [], (e['ref'] if e else ''), 0 if first else 1])
            stats['fold'] += 1
        if fl: cx['fold'] = fl
        # 말투 통일본(해요체) 반영
        if cx.get('g'): cx['g'] = [TONE.get(f'g|{b}|{c}|{i}', x.replace('읽기 길잡이 · ', '')) for i, x in enumerate(cx['g'])]
        for j, f in enumerate(cx.get('fold', [])):
            f[4] = [TONE.get(f'f|{b}|{c}|{j}|{i}', l) for i, l in enumerate(f[4])]
        if cx: X[str(c)] = cx
    json.dump(X, open(f'{APP}/bible/x/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))

# ---------- 8) 해설 카드 (말투 다듬은 결과 반영) ----------
NO = {}
for f in sorted(glob.glob(f'{R0}/notes/out/*.jsonl')):
    for l in open(f):
        o = json.loads(l); NO[o['id']] = o
def build_note(nid):
    n = json.loads(json.dumps(NR[nid])); o = NO.get(nid)
    if o:
        n['brief'] = o.get('brief') or n['brief']
        for bi, ii, pi, t in o.get('ps', []):
            try: n['blocks'][bi]['items'][ii]['p'][pi] = t
            except Exception: pass
    bl = []
    for blk in n['blocks']:
        its = []
        for it in blk['items']:
            ps = [p for p in it['p'] if p and p.strip()]
            if not (ps or it['terms'] or it.get('form')): continue
            x = {}
            if it['h']: x['h'] = it['h']
            if ps: x['p'] = ps
            if it['terms']: x['tm'] = it['terms']
            if it.get('form'): x['f'] = it['form']
            if it['src']: x['src'] = it['src']
            its.append(x)
        if its: bl.append({'s': re.sub(r'\s*—\s*조금 더 읽기$', '', blk['s']), 'it': its})
    out = {'k': n['k'], 'b': n['badge'], 'l': n['loc'], 't': n['title'], 's': n['brief']}
    if n['terms']: out['tm'] = n['terms']
    if bl: out['bl'] = bl
    if n['src']: out['src'] = n['src']
    return out
N2 = {}
for f in sorted(glob.glob(f'{R0}/notes2/out/*.json')):
    o = json.load(open(f)); N2[o['id']] = o
def build_note2(nid):
    o = N2[nid]; old = NR.get(nid, {})
    out = {'k': o.get('k') or old.get('k'), 'b': old.get('badge', ''), 'l': o.get('ref') or old.get('loc', ''), 't': o['title'], 's': o.get('core', '')}
    tm = [list(x)[:3] for x in o.get('expr') or [] if x and x[0]]
    if tm: out['tm'] = tm
    bl = []
    if o.get('body'): bl.append({'s': '본문 해설', 'it': [{'p': [p for p in o['body'] if p.strip()]}]})
    its = [{'h': d.get('h', ''), 'p': [p for p in d.get('p') or [] if p.strip()]} for d in o.get('deep') or [] if d.get('p')]
    if its: bl.append({'s': '더 깊이 읽기', 'it': its})
    if bl: out['bl'] = bl
    src = [[x.get('t', ''), x.get('u', '')] for x in o.get('src') or [] if x.get('t') or x.get('u')]
    if src: out['src'] = src
    return out
allnotes = 0; newnotes = 0
for book, b, let, pkey in BOOKS:
    d = {nid: (build_note2(nid) if nid in N2 else build_note(nid)) for nid in sorted(used_notes[b]) if nid in NR}
    newnotes += sum(1 for nid in d if nid in N2)
    allnotes += len(d)
    json.dump(d, open(f'{APP}/bible/nt/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(dict(stats), 'notes per-book total', allnotes, 'new cards', newnotes, 'new cards not linked', sorted(set(N2) - set().union(*used_notes.values()))[:20])
# ---------- 9) 신약 사본 차이 메모 (원어 대조 10-18, 확인된 것만) ----------
VN = collections.defaultdict(lambda: collections.defaultdict(dict)); nvar = nchk = 0
for o in json.load(open('/home/claude/bw/verify/notes.json')):
    if o.get('t') != 'var' or o['b'] < 40: continue
    if '확인 필요' in o['note']: nchk += 1; continue
    VN[o['b']][str(o['c'])].setdefault(str(o['v']), []).append({'he': '', 'rd': '', 'm': '사본 차이', 't': o['note']}); nvar += 1
for b, d in VN.items():
    json.dump({c: {'vn': dict(v)} for c, v in d.items()}, open(f'{APP}/bible/x/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('NT var memos', nvar, 'books', sorted(VN), 'held (확인 필요)', nchk)
json.dump(sorted(set(range(1, 13)) | set(VN)), open(f'{APP}/bible/xbooks.json', 'w'))
for p in sorted(glob.glob(f'{APP}/bible/*/*.json'))[:0]: pass
os.system(f'du -sh {APP}/bible/mz {APP}/bible/x {APP}/bible/nt {APP}/bible/he; ls -la {APP}/bible/lin.json')

# ---------- 10) 13~66권 인물·지명 연결 (10-24): 1~12권에서 쓴 카드를 같은 사람·같은 곳에만 연결 ----------
import linkrules
LT = collections.defaultdict(set); LK = {}
for b in range(1, 13):
    for c, cx in json.load(open(f'{APP}/bible/x/{b:02d}.json')).items():
        for v, ls in (cx.get('ln') or {}).items():
            for nid, term, kind in ls:
                if kind in ('person', 'place'): LT[term].add(nid); LK[nid] = kind
PART2 = ["이라고", "이라", "이었", "이고", "이며", "이요", "이니", "이에", "이지", "이시", "이신", "이셨", "이야", "이랑", "이네", "이여", "이다", "에게", "에서", "한테", "처럼", "보다", "부터", "까지", "으로", "하고", "조차", "마저",
         "이", "가", "은", "는", "을", "를", "의", "에", "과", "와", "도", "만", "님", "로", "였", "뿐", "씨", "네", "왕", "성", "들", "께서", "께", "아", "야", "여", "이시여", "은요", "는요"]
def findterm2(text, term):
    i = text.find(term)
    while i >= 0:
        j = i + len(term); before = text[i - 1] if i > 0 else ''; rest = text[j:j + 3]
        if not isHan(before) and (not isHan(text[j:j + 1]) or any(rest.startswith(p) for p in PART2)): return i
        i = text.find(term, j)
    return -1
def allowed(scope, ex, b, c):
    if ex and (b, c) in ex: return False
    if scope is None: return True
    return b in scope or (b, c) in scope
RULE = {}
for term, ids in LT.items():
    if term in linkrules.DROP: continue
    if term in linkrules.R:
        RULE[term] = [(r[0], r[1], r[2] if len(r) > 2 else None) for r in linkrules.R[term]]
    elif len(ids) == 1:
        RULE[term] = [(next(iter(ids)), None, None)]
lnk = collections.Counter(); used13 = collections.defaultdict(set); review = []
XB = set(json.load(open(f'{APP}/bible/xbooks.json')))
for b in range(13, 67):
    xp = f'{APP}/bible/x/{b:02d}.json'
    X = json.load(open(xp)) if os.path.exists(xp) else {}
    nchap = len(json.load(open(f'{KRV}/{b:02d}.json')))
    for c in range(1, nchap + 1):
        ch = MZ[b][c - 1]
        if not ch: continue
        seen = set(); ln = {}
        for n, text in enumerate(ch['v'], 1):
            flat = text.replace('\n', ' ')
            for term in sorted(RULE, key=len, reverse=True):
                for nid, scope, ex in RULE[term]:
                    if nid in seen or not allowed(scope, ex, b, c): continue
                    if findterm2(flat, term) >= 0:
                        ln.setdefault(str(n), []).append([nid, term, LK.get(nid, 'person')]); seen.add(nid); used13[b].add(nid); lnk[term] += 1
        if ln:
            X.setdefault(str(c), {})['ln'] = ln
    if X:
        json.dump(X, open(xp, 'w'), ensure_ascii=False, separators=(',', ':')); XB.add(b)
    if used13[b]:
        d = {nid: (build_note2(nid) if nid in N2 else build_note(nid)) for nid in sorted(used13[b]) if nid in NR}
        json.dump(d, open(f'{APP}/bible/nt/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(sorted(XB), open(f'{APP}/bible/xbooks.json', 'w'))
print('13~66 links', sum(lnk.values()), 'terms', len(lnk), 'books', len(used13), 'cards', len(set().union(*used13.values())))
json.dump(dict(lnk.most_common()), open(f'{R0}/notes2/links_13_66.json', 'w'), ensure_ascii=False, indent=0)

# ---------- 11) 13~66권 새 해설 카드(notes3/out): 선정한 낱말에 밑줄 + also 자리에도 ----------
import subprocess as _sp7; _sp7.run(['python3', f'{R0}/notes7/norm.py'], stdout=_sp7.DEVNULL)   # 전권 훑기 카드 꼴 바로잡기
_D7 = set(json.load(open(f'{R0}/notes7/done.json'))); _DONE7 = {tuple(ch_) for p_ in json.load(open(f'{R0}/notes7/plan.json')) if p_['id'] in _D7 for ch_ in p_['chs']}
N3 = {}; LK3 = {}   # 11-18: 'link' 카드 = 새 카드 대신 이미 있는 카드로 연결(같은 원어·같은 뜻)
for f in sorted(glob.glob(f'{R0}/notes3/out/*.json')):
    o = json.load(open(f))
    if str(o.get('id', '')).startswith('sw-') and (o.get('b'), o.get('c')) not in _DONE7: continue   # 전권 훑기: 끝난 묶음의 장만
    if o.get('link'): LK3[o['id']] = o; continue
    _al = o.get('also') or []
    if any(not isinstance(r, str) for r in _al):  # also에 [주소, 낱말] 꼴이 섞이면 alt로 옮김
        o['alt'] = (o.get('alt') or []) + [list(r)[:2] for r in _al if isinstance(r, (list, tuple)) and len(r) >= 2]; o['also'] = [r for r in _al if isinstance(r, str)]
    N3[o['id']] = o; N2[o['id']] = o
BK = {nm: i + 1 for i, nm in enumerate(json.load(open(f'{R0}/book_names.json')))}
def parse_ref(r):
    if isinstance(r, (list, tuple)): r = r[0] if r else ''
    if not isinstance(r, str): return None
    m = re.match(r'^\s*(.+?)\s+(\d+):(\d+)', r or '')
    return (BK.get(m.group(1)), int(m.group(2)), int(m.group(3))) if m and BK.get(m.group(1)) else None
add3 = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
n3 = 0
def _flex3(text, term):  # 낱말 그대로 찾고, 없으면 사이에 괄호 풀이가 끼어든 꼴로 찾아 그 자리 글자를 돌려준다
    if findterm2(text, term) >= 0: return term
    m = re.search('(?:\\([^()]{1,24}\\))?'.join(re.escape(ch_) for ch_ in term), text)
    return m.group(0) if m else None
for nid, o in N3.items():
    spots = [(o['b'], o['c'], o['v'])] + [p for p in (parse_ref(r) for r in o.get('also') or []) if p]
    for b, c, v in spots:
        ch = MZ.get(b) and MZ[b][c - 1]
        if not ch or v > len(ch['v']): continue
        tm3 = _flex3(ch['v'][v - 1].replace('\n', ' '), o['term'])
        if not tm3: continue
        e3 = [nid, tm3, o.get('k') or 'hebrew']
        if nid.startswith('sw-') and (b, c, v) != (o['b'], o['c'], o['v']):   # 다른 절에서 건너온 카드: 왜 여기 걸렸는지 한 줄
            w3 = next((t_ for r_, t_ in (o.get('alsow') or {}).items() if parse_ref(r_) == (b, c, v) and isinstance(t_, str) and t_.strip()), '')
            e3.append(f"이 해설은 {o.get('ref') or ''}에 달린 카드예요. " + (w3 if w3 else "같은 말이나 같은 그림이 이 절에도 이어져서 여기에도 걸었어요."))
        add3[b][c][str(v)].append(e3); n3 += 1
for nid, o in LK3.items():
    if o['link'] not in N2: continue
    for bb, cc, vv in [(o['b'], o['c'], o['v'])] + [p for p in (parse_ref(r) for r in o.get('also') or []) if p]:
        ch = MZ.get(bb) and MZ[bb][cc - 1]
        tm3 = ch and vv <= len(ch['v']) and _flex3(ch['v'][vv - 1].replace('\n', ' '), o['term'])
        if tm3:
            e3 = [o['link'], tm3, o.get('k') or 'hebrew']
            if nid.startswith('sw-'):
                r3 = N2[o['link']].get('ref') or ''
                e3.append((f"이 해설은 {r3}에 달린 카드예요. " if r3 else "이 해설은 다른 절에 달린 카드예요. ") + (f"이 절과 이어지는 까닭: {o['why']}" if isinstance(o.get('why'), str) and o['why'].strip() else "같은 말이나 같은 그림이 이 절에도 이어져서 여기에도 걸었어요."))
            add3[bb][cc][str(vv)].append(e3); n3 += 1
# 11b) 공통 링크(10-26 사용자: 시편에 반복되는 낱말은 새 카드 대신 기존 카드로): 카드의 우리말 낱말 + 원어(자음)가 함께 있는 다른 절에도 같은 카드 연결
import unicodedata
def _cons(w):
    w = unicodedata.normalize('NFD', w.split('/')[-1] if '/' in w and len(w.split('/')[-1]) > 1 else w.replace('/', ''))
    return ''.join(ch for ch in w if not unicodedata.combining(ch) and ch not in '־׀').lower()
SEL3 = {}
for sf in (f'{R0}/notes3/ot_selection.json', f'{R0}/notes3/nt_selection.json'):
    if os.path.exists(sf):
        for o in json.load(open(sf)): SEL3[o['id']] = o
def _orig_hit(b, c, v, toks):
    op = f'/home/claude/bw/orig/{b:02d}/{c:03d}.json'
    if not os.path.exists(op): return False
    O = json.load(open(op)); vs = [str(v)] + ([str(v - 1), str(v + 1)] if b == 19 else [])
    for vv in vs:
        ws = [_cons(w[0]) for w in O.get(vv, [])] + [_cons(w[1]) for w in O.get(vv, []) if b >= 40]
        if all(any(t in w for w in ws) for t in toks): return True
    return False
na = 0; ALT = {}
for nid, o in N3.items():
    s = SEL3.get(nid); orig = (s or {}).get('orig') or ''
    toks = [_cons(t) for t in re.split(r'[\s,/·]+', orig) if len(_cons(t)) >= 2]
    if not toks or len(o['term']) < 2: continue
    have = {(o['b'], o['c'], o['v'])} | {p for p in (parse_ref(r) for r in o.get('also') or []) if p}
    for b in range(13, 67):
        if (b < 40) != (o['b'] < 40): continue
        for ci, ch in enumerate(MZ.get(b) or [], 1):
            if not ch: continue
            for vi, text in enumerate(ch['v'], 1):
                if (b, ci, vi) in have or findterm2(text.replace('\n', ' '), o['term']) < 0: continue
                if _orig_hit(b, ci, vi, toks):
                    add3[b][ci][str(vi)].append([nid, o['term'], o.get('k') or 'hebrew']); na += 1; ALT.setdefault(nid, []).append(f'{b}:{ci}:{vi}')
    for r, t in o.get('alt') or []:  # 다른 우리말로 옮긴 같은 낱말: [주소, 그 자리 낱말]
        p = parse_ref(r)
        if p and findterm2(MZ[p[0]][p[1] - 1]['v'][p[2] - 1].replace('\n', ' '), t) >= 0:
            add3[p[0]][p[1]][str(p[2])].append([nid, t, o.get('k') or 'hebrew']); na += 1
json.dump(ALT, open(f'{R0}/notes3/autolinks.json', 'w'), ensure_ascii=False, indent=0)
print('13~66 common links', na)
XB = set(json.load(open(f'{APP}/bible/xbooks.json')))
for b, chs in add3.items():
    xp = f'{APP}/bible/x/{b:02d}.json'; X = json.load(open(xp)) if os.path.exists(xp) else {}
    for c, vs in chs.items():
        ln = X.setdefault(str(c), {}).setdefault('ln', {})
        for v, ls in vs.items():
            cur = ln.setdefault(v, [])
            for l in ls:
                if not any(x[0] == l[0] for x in cur): cur.append(l)
    json.dump(X, open(xp, 'w'), ensure_ascii=False, separators=(',', ':')); XB.add(b)
    np_ = f'{APP}/bible/nt/{b:02d}.json'; d = json.load(open(np_)) if os.path.exists(np_) else {}
    for c, vs in chs.items():
        for v, ls in vs.items():
            for l in ls: d[l[0]] = build_note2(l[0])
    json.dump(d, open(np_, 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(sorted(XB), open(f'{APP}/bible/xbooks.json', 'w'))
print('13~66 new cards', len(N3), 'underlines', n3)

# ---------- 11c) 링크 원어 검증 (11-03 사용자: 만나(음식) 카드가 "그를 만나"에 붙는 식의 엉뚱한 링크 → 카드 원어가 그 절에 없으면 뺌) ----------
sys.path.insert(0, f'{R0}/tools')
import linkaudit
linkaudit.run(write=True, report=f'{R0}/notes3/linkaudit.json')

# ---------- 11d) 11-18 장 층(notes6/out): 13~66권 t·q·g·one·sp·fold, 1~12권 q·one ----------
N6 = f'{R0}/notes6/out'
if os.path.isdir(N6):
    ch6 = collections.defaultdict(dict)
    for fp in sorted(glob.glob(f'{N6}/*.json')):
        b6 = int(os.path.basename(fp).split('-')[0])
        try: d6 = json.load(open(fp))
        except Exception as e: print('notes6 읽기 실패', fp, e); continue
        if isinstance(d6.get('장'), dict): d6 = d6['장']
        for c6, v6 in d6.items(): ch6[b6][str(int(c6))] = v6
    for b6, chs in ch6.items():
        xp = f'{APP}/bible/x/{b6:02d}.json'; X = json.load(open(xp)) if os.path.exists(xp) else {}
        keys = ('q', 'one') if b6 <= 12 else ('t', 'q', 'g', 'one', 'sp', 'fold')
        for c6, v6 in chs.items():
            cx = X.setdefault(c6, {})
            for k6 in keys:
                if v6.get(k6): cx[k6] = v6[k6]; stats['ch6_' + k6] += 1
        json.dump(X, open(xp, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('장 층 반영:', {k: v for k, v in stats.items() if k.startswith('ch6_')})

# ---------- 12) 설교 카드(10-25, 사용자 설교 원고집 → 요약 카드, 원고 전문은 싣지 않음) ----------
SM = []
for f in sorted(glob.glob('/home/claude/sermons/out/*.json')):
    if f.endswith('-notes.json'): continue
    o = json.load(open(f))
    SM.append({k: o[k] for k in ('sid', 'preacher', 'place', 'series', 'no', 'title', 'refs', 'spans', 'core', 'outline', 'summary', 'reading', 'apply', 'pages') if k in o})
    rp = f'/home/claude/sermons/refs/{o["sid"]}.json'
    SM[-1]['m'] = [{k: r.get(k) for k in ('ref', 'spans', 'type', 'sure', 'how', 'quote')} for r in (json.load(open(rp)) if os.path.exists(rp) else [])]
json.dump(SM, open(f'{APP}/bible/sm.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# 절·장 색인: 12절 이하 범위는 절마다, 그보다 길면 장 단위
IDX = collections.defaultdict(lambda: {'v': collections.defaultdict(list), 'ch': []}); nv = nc = 0; bad = []
for s_ in SM:
    for i, r in enumerate(s_.get('m') or []):
        for sp in r.get('spans') or []:
            try: B, C, V1, V2 = sp
            except Exception: bad.append((s_['sid'], r.get('ref'))); continue
            if not (MZ.get(B) and 0 < C <= len(MZ[B]) and MZ[B][C - 1]): bad.append((s_['sid'], r.get('ref'))); continue
            nvs = len(MZ[B][C - 1]['v']); V2 = min(V2, nvs)
            key = f'{B}:{C}'
            if V2 - V1 + 1 > 12: IDX[key]['ch'].append([s_['sid'], i]); nc += 1
            else:
                for v in range(V1, V2 + 1): IDX[key]['v'][str(v)].append([s_['sid'], i]); nv += 1
json.dump({k: {'v': dict(d['v']), 'ch': d['ch']} for k, d in IDX.items()}, open(f'{APP}/bible/smv.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(SM, open(f'{APP}/bible/sm.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('sermon cards', len(SM), 'mentions', sum(len(x.get('m') or []) for x in SM), 'verse links', nv, 'chapter links', nc, 'chapters', len(IDX), 'bad', bad[:10])

# ---------- 13) 설교 전문(10-25, 두 목사님 공개 허락 — 사용자 확인) : 흐름 점검·보완한 수정본 full/*.json ----------
nz = lambda t: re.sub(r'\s', '', t or '')
os.makedirs(f'{APP}/bible/smt', exist_ok=True)
BN = json.load(open(f'{R0}/book_names.json'))
pl_tot = pl_ok = 0
for f in sorted(glob.glob('/home/claude/sermons/full/*.json')):
    if '.log.' in f: continue
    d = json.load(open(f))
    if f.endswith('-notes.json'):
        json.dump({'book': d.get('book', ''), 'paras': [{'k': p['k'], 't': p['t']} for p in d['paras']]}, open(f'{APP}/bible/smt/{os.path.basename(f)}', 'w'), ensure_ascii=False, separators=(',', ':')); continue
    sid = d['sid']; refs = json.load(open(f'/home/claude/sermons/refs/{sid}.json'))
    paras = [{'k': p['k'], 't': p['t']} for p in d['paras']]
    P = [nz(p['t']) for p in paras]; rest = []
    for i, r in enumerate(refs):
        if r.get('type') == '본문': continue          # 따로 풀지 않은 본문 절은 절 번호(금색)와 본문 줄 링크로 이어짐
        pl_tot += 1; q = nz(r.get('quote')); hit = None
        if q and len(q) >= 6:
            hit = next((k for k, t in enumerate(P) if q[:40] in t), None)
        if hit is None:
            for B, C, V1, V2 in r.get('spans') or []:
                bn = BN[B - 1]; pats = [f'{bn}{C}장{V1}절', f'{bn}{C}편{V1}절', f'{bn}{C}:{V1}', f'{bn}{C}장', f'{bn}{C}편'] + ([f'{V1}절'] if r.get('type') == '본문 절' else [])
                hit = next((k for k, t in enumerate(P) if any(p_ in t for p_ in pats)), None)
                if hit is not None: break
        if hit is None: rest.append(i)
        else: paras[hit].setdefault('m', []).append(i); pl_ok += 1
    pre = sid.rsplit('-', 1)[0]
    json.dump({'sid': sid, 'book': d.get('book', ''), 'notes': f'{pre}-notes' if os.path.exists(f'/home/claude/sermons/full/{pre}-notes.json') else '', 'paras': paras, 'rest': rest},
              open(f'{APP}/bible/smt/{sid}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('sermon full texts placed', pl_ok, '/', pl_tot, '(나머지는 전문 끝 목록)')

# ---------- 12b) 11-06 원어 수정 메모(2d)를 13~66권 x 파일에도 넣기 (1~12권은 7)에서 이미 들어감) ----------
XB = set(json.load(open(f'{APP}/bible/xbooks.json'))); nfx = 0
for b in sorted({k[0] for k, ms in memos.items() if k[0] > 12 and any(m.get('fx') or m.get('ix') for m in ms)}):
    xp = f'{APP}/bible/x/{b:02d}.json'; X = json.load(open(xp)) if os.path.exists(xp) else {}
    for (bb, c, v), ms in memos.items():
        if bb != b: continue
        cur = X.setdefault(str(c), {}).setdefault('vn', {}).setdefault(str(v), [])
        for m in ms:
            if m.get('fx') or m.get('ix'):
                same = [i for i, x in enumerate(cur) if (x.get('fx') and m.get('fx') and x.get('now') == m['now']) or (x.get('ix') and m.get('ix') and x.get('he') == m.get('he'))]
                if same: cur[same[0]] = m
                else: cur.insert(0, m); nfx += 1
    json.dump(X, open(xp, 'w'), ensure_ascii=False, separators=(',', ':')); XB.add(b)
json.dump(sorted(XB), open(f'{APP}/bible/xbooks.json', 'w'))
print('fx memos 13~66', nfx)

# ---------- 13) 11-05 사용자: 해설·메모의 원어 발음 이름 → 개역한글 이름(발음은 괄호로) ----------
sys.path.insert(0, f'{R0}/names')
import namefix
namefix.run()

# ---------- 99) 11-20: 다른 책 카드로 이어지는 밑줄(연결 카드·also) — 그 카드를 이 책 nt에도 실어 준다(앱은 읽는 책의 nt에서만 카드를 찾음) ----------
def _xfill(root):
    import json as _j, os as _o
    allc = {}
    for b in range(1, 67):
        p = f'{root}/nt/{b:02d}.json'
        if _o.path.exists(p):
            for k, v in _j.load(open(p)).items(): allc.setdefault(k, v)
    n = miss = 0
    for b in range(1, 67):
        px, pn = f'{root}/x/{b:02d}.json', f'{root}/nt/{b:02d}.json'
        if not _o.path.exists(px): continue
        nt = _j.load(open(pn)) if _o.path.exists(pn) else {}
        ch = False
        for c, xc in _j.load(open(px)).items():
            for v, ls in (xc.get('ln') or {}).items():
                for l in ls:
                    i = l[0]
                    if i in nt or str(i).startswith(('p:', 'g:', 's:')): continue
                    if i in allc: nt[i] = allc[i]; n += 1; ch = True
                    else: miss += 1
        if ch: _j.dump(nt, open(pn, 'w'), ensure_ascii=False)
    print('다른 책 카드 실어 주기', n, '끝내 없는 카드', miss)
def _xclean(root):
    import json as _j, os as _o
    n = 0
    for b in range(1, 67):
        px, pm = f'{root}/x/{b:02d}.json', f'{root}/mz/{b:02d}.json'
        if not _o.path.exists(px) or not _o.path.exists(pm): continue
        X = _j.load(open(px)); M = _j.load(open(pm)); ch = False
        for c, xc in X.items():
            ln = xc.get('ln') or {}
            for v, ls in list(ln.items()):
                try: t = M[int(c) - 1]['v'][int(v) - 1].replace('\n', ' ')
                except Exception: continue
                keep = [l for l in ls if str(l[1]) in t]
                if len(keep) != len(ls):
                    n += len(ls) - len(keep); ch = True
                    if keep: ln[v] = keep
                    else: del ln[v]
        if ch: _j.dump(X, open(px, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('본문에 없는 옛 밑줄 지움', n)
_xclean(f'{APP}/bible')
_xfill(f'{APP}/bible')

# ---------- 99) 12-06 전권 훑기 뒷손질(notes7): 잘못 붙은 연결 떼기 · 켈러 지점(kp) · 대화 고침(sp) ----------
_x7 = {}
def _X7(b):
    if b not in _x7:
        p = f'{APP}/bible/x/{b:02d}.json'; _x7[b] = json.load(open(p)) if os.path.exists(p) else None
    return _x7[b]
n_ul = n_kp = n_sp = 0
_UL7 = json.load(open(f'{R0}/notes7/unlink.json')) if os.path.exists(f'{R0}/notes7/unlink.json') else []
for f7 in sorted(glob.glob(f'{R0}/notes7/unlink/*.jsonl')):
    for l7 in open(f7):
        try: o7 = json.loads(l7); _UL7.append([int(o7['b']), int(o7['c']), int(o7['v']), o7['id']])
        except Exception: pass
if _UL7:
    for b, c, v, cid in _UL7:
        X = _X7(b); ln = X and X.get(str(c), {}).get('ln', {})
        if ln and ln.get(str(v)):
            k0 = len(ln[str(v)]); ln[str(v)] = [l for l in ln[str(v)] if l[0] != cid]; n_ul += k0 - len(ln[str(v)])
            if not ln[str(v)]: del ln[str(v)]
for nid, o in LK3.items():   # 연결 카드에 kp 가 있으면(기존 카드가 이미 충분히 다루는 켈러 지점) 그 절도 주황
    if not isinstance(o.get('kp'), dict) or not nid.startswith('sw-'): continue
    X = _X7(o['b']); ch = X and X.get(str(o['c']))
    if ch and any(l[0] == o['link'] for l in ch.get('ln', {}).get(str(o['v']), [])):
        ch.setdefault('kp', {}).setdefault(str(o['v']), []).append(o['link']); n_kp += 1
for nid, o in N3.items():
    kp = o.get('kp')
    if not isinstance(kp, dict) or not nid.startswith('sw-'): continue
    X = _X7(o['b']); ch = X and X.get(str(o['c']))
    if not ch or not any(l[0] == nid for l in ch.get('ln', {}).get(str(o['v']), [])): continue
    ch.setdefault('kp', {}).setdefault(str(o['v']), []).append(nid); n_kp += 1
for f in [f_ for f_ in sorted(glob.glob(f'{R0}/notes7/sp/*.jsonl')) if os.path.basename(f_)[:-6] in set(json.load(open(f'{R0}/notes7/done.json')))]:
    for l in open(f):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l); b, c, v, li = int(o['b']), int(o['c']), int(o['v']), int(o['line'])
        except Exception: continue
        X = _X7(b); ch = X and X.get(str(c))
        if not ch or not o.get('who'): continue
        lst = ch.setdefault('sp', {}).setdefault(str(v), []); hit = [e for e in lst if e[0] == li]
        if hit: hit[0][1] = o['who']; hit[0][2] = o.get('to') or hit[0][2]
        else: lst.append([li, o['who'], o.get('to') or '', o.get('kind') or 'speech', '']); lst.sort(key=lambda e: e[0])
        n_sp += 1
n_vf = 0   # 절 풀이(vn) 설명 고침: 근거 없이 '그림'으로만 말한 풀이를 근거 있는 글로 바꾼다(notes7/vnfix)
for f7 in sorted(glob.glob(f'{R0}/notes7/vnfix/*.jsonl'), key=lambda p: ({'gr': 1, 'g2': 2}.get(os.path.basename(p)[:2], 0), p)):   # 12-08: 문법 보충(1차 gr→2차 g2)은 맨 뒤에
    for l7 in open(f7):
        try: o7 = json.loads(l7)
        except Exception: continue
        X = _X7(int(o7['b'])); ch = X and X.get(str(o7['c']))
        for m7 in (ch or {}).get('vn', {}).get(str(o7['v']), []):
            if (o7.get('now') and m7.get('now') == o7['now']) or (o7.get('he') and m7.get('he') == o7['he']):
                if o7.get('drop'): m7['_drop'] = 1
                if o7.get('t'): m7['t'] = o7['t']
                if o7.get('now2'): m7['now'] = o7['now2']
                n_vf += 1
print('절 풀이 고침', n_vf)
# 12-12: 지금 본문에 없는 '우리 본문' 말을 내세운 옛 절 풀이 — 같은 절에 같은 원어(he)의 맞는 풀이가 있으면 지움. vnfix 'drop'도 여기서 지움
n_stale = 0
_glS = lambda t: re.sub(r'\([^()]{1,30}\)', '', t).replace('\n', ' ')
for b7 in range(1, 67):
    X = _X7(b7); mzS = MZ.get(b7)
    if not X or not mzS: continue
    for c7, ch7 in X.items():
        if not c7.isdigit() or int(c7) > len(mzS) or not mzS[int(c7) - 1]: continue
        for v7, ms7 in (ch7.get('vn') or {}).items():
            if not v7.isdigit() or int(v7) > len(mzS[int(c7) - 1]['v']): continue
            raw7 = mzS[int(c7) - 1]['v'][int(v7) - 1]; vt7 = _glS(raw7); vt27 = raw7.replace('\n', ' ')
            okS = lambda n: bool(n) and (_glS(n) in vt7 or n.replace('\n', ' ') in vt27)
            keep7 = []
            for mm7 in ms7:
                if mm7.get('_drop'): n_stale += 1; continue
                n7 = mm7.get('now')
                if n7 and not okS(n7) and any(o7_ is not mm7 and okS(o7_.get('now')) and (o7_.get('he') == mm7.get('he') or o7_.get('was') == n7) for o7_ in ms7):
                    n_stale += 1; continue
                keep7.append(mm7)
            ch7['vn'][v7] = keep7
print('어긋난 옛 절 풀이 지움', n_stale)
n_one = 0   # 장 요약(one)은 그 장 본문의 문장이다: 본문이 바뀌어 어긋난 문장은 지금 본문의 가장 가까운 문장으로 바꾼다(끝난 책만)
import difflib as _df7
_gl7 = lambda t: re.sub(r'\([^()]{1,24}\)', '', t)
for b7 in sorted({bc[0] for bc in _DONE7}):
    X = _X7(b7); mz7 = MZ.get(b7)
    if not X or not mz7: continue
    for c7, ch7 in X.items():
        one7 = ch7.get('one')
        if not isinstance(one7, str) or not one7.strip() or not c7.isdigit() or int(c7) > len(mz7): continue
        flat7 = _gl7(' '.join(v_.replace('\n', ' ') for v_ in mz7[int(c7) - 1]['v']))
        sents7 = [x_.strip() for x_ in re.findall(r'[^.!?”’]+[.!?]+[”’]*', flat7) if x_.strip()]
        parts7 = [x_.strip() for x_ in re.findall(r'[^.!?”’]+[.!?]+[”’]*|[^.!?”’]+$', one7) if x_.strip()]; new7 = []; ch_ = False
        for p_ in parts7:
            if _gl7(p_) in flat7: new7.append(p_); continue
            best = max(sents7, key=lambda s_: _df7.SequenceMatcher(None, _gl7(p_), s_).ratio(), default='')
            if best and _df7.SequenceMatcher(None, _gl7(p_), best).ratio() >= 0.6: new7.append(best); ch_ = True
            else: new7.append(p_)
        if ch_: ch7['one'] = ' '.join(new7); n_one += 1
print('장 요약 문장 맞춤', n_one)
n_rl = 0   # 링크 감사에서 떨어진 sw- 연결 카드는 자기 절에 다시 건다(작업자가 직접 보고 건 것)
for nid, o in LK3.items():
    if not nid.startswith('sw-') or o['link'] not in N2: continue
    X = _X7(o['b']); ch = X and X.get(str(o['c']))
    mzc = MZ.get(o['b']) and MZ[o['b']][o['c'] - 1]
    if not ch or not mzc or o['v'] > len(mzc['v']): continue
    cur = ch.setdefault('ln', {}).setdefault(str(o['v']), [])
    if any(l[0] == o['link'] for l in cur): continue
    tm3 = _flex3(mzc['v'][o['v'] - 1].replace('\n', ' '), o['term'])
    if not tm3: continue
    r3 = N2[o['link']].get('ref') or ''
    cur.append([o['link'], tm3, o.get('k') or 'hebrew', (f"이 해설은 {r3}에 달린 카드예요. " if r3 else "이 해설은 다른 절에 달린 카드예요. ") + (f"이 절과 이어지는 까닭: {o['why']}" if isinstance(o.get('why'), str) and o['why'].strip() else "같은 말이나 같은 그림이 이 절에도 이어져서 여기에도 걸었어요.")]); n_rl += 1
    if isinstance(o.get('kp'), dict): ch.setdefault('kp', {}).setdefault(str(o['v']), []).append(o['link'])
print('다시 건 연결 카드', n_rl)
for b, X in _x7.items():
    if X is not None: json.dump(X, open(f'{APP}/bible/x/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
n_cf = 0; _cfm = []
if os.path.exists(f'{R0}/notes7/cardfix.json'):   # 옛 본문 문장을 인용하는 기존 카드: 그 문장만 지금 본문으로
    CF7 = json.load(open(f'{R0}/notes7/cardfix.json'))
    for f7 in sorted(glob.glob(f'{R0}/notes7/cardfix/*.jsonl'), key=lambda p: ({'gr': 1, 'g2': 2}.get(os.path.basename(p)[:2], 0), p)):   # 12-08: 문법 보충(1차 gr→2차 g2)은 맨 뒤에   # 작업자가 낸 고침(묶음별)
        for l7 in open(f7):
            try: o7 = json.loads(l7); CF7.append([o7['id'], o7['old'], o7['new']])
            except Exception: pass
    CF7 = [c7 for c7 in CF7 if isinstance(c7[1], str) and len(c7[1]) >= 4 and isinstance(c7[2], str) and c7[2].strip()]
    for np7 in sorted(glob.glob(f'{APP}/bible/nt/*.json')):
        d7 = json.load(open(np7)); ch7 = False
        for cid, old, new in CF7:
            if cid in d7:
                t7 = json.dumps(d7[cid], ensure_ascii=False)
                if old in t7: d7[cid] = json.loads(t7.replace(old, new)); ch7 = True; n_cf += 1
        if ch7: json.dump(d7, open(np7, 'w'), ensure_ascii=False, separators=(',', ':'))
print('기존 카드 문장 손보기', n_cf)
_spS = _iu_s = None
import importlib.util as _iuS
_spS = _iuS.spec_from_file_location('scrub', f'{R0}/notes7/scrub.py'); _scS = _iuS.module_from_spec(_spS); _spS.loader.exec_module(_scS)
print('작업 말 걷어 내기', _scS.run(APP))   # 12-12: 요약 도구·이번 꾸러미·우리 자료에 없어 등
_spP = _iuS.spec_from_file_location('para', f'{R0}/notes7/para.py'); _paP = _iuS.module_from_spec(_spP); _spP.loader.exec_module(_paP)
print('전권 훑기 뒷손질: 뗀 연결', n_ul, '켈러 지점', n_kp, '대화 고침', n_sp)

# ---------- 100) 11-29 대화 표시 자료(dg): 말풍선·밝은 종이 줄 부호를 x 파일에 넣는다 ----------
import importlib.util as _iu
_sp = _iu.spec_from_file_location('dialog', f'{R0}/tools/dialog.py'); _dg = _iu.module_from_spec(_sp); _sp.loader.exec_module(_dg)
print('대화 표시', dict(_dg.run(f'{APP}/bible')))

# ---------- 101) 12-08 사용자: 고친 곳마다 원어 형태(어간·시제·태·인칭)를 근거로 보이게 — notes7/forms.py ----------
_sp2 = _iu.spec_from_file_location('forms', f'{R0}/notes7/forms.py'); _fm = _iu.module_from_spec(_sp2); _sp2.loader.exec_module(_fm)
print('원어 형태 표시', _fm.run(f'{APP}/bible'))
# 12-12 사용자: 모든 원어 해설을 '형태 뜻 → 맥락 → 가능한 해석 → 한글 번역이 놓친 것 → 원어 근거'로 다시 씀 (notes7/formfix/*.jsonl, 문단 통째 바꿈)
import shutil as _shFF
_FFn = 0; _FFmiss = []
_ffdone = set(json.load(open(f'{R0}/notes7/ff/done.json'))) if os.path.exists(f'{R0}/notes7/ff/done.json') else set()   # 검사(ffqa) 통과한 묶음만
_ffrows = [json.loads(l) for f in sorted(glob.glob(f'{R0}/notes7/formfix/*.jsonl')) if os.path.basename(f)[:-6] in _ffdone for l in open(f) if l.strip()]
if _ffrows:
    _ffby = {}
    for r in _ffrows: _ffby.setdefault(int(r['id'].split('-')[1]) if r['id'].startswith('sw-') else r.get('b'), []).append(r)
    for f in sorted(glob.glob(f'{APP}/bible/nt/*.json')):
        bb = int(os.path.basename(f)[:2]); d = json.load(open(f)); rows = [r for r in _ffrows if r['id'] in d]   # 다른 책에 실어 준 같은 카드도 함께
        if not rows: continue
        for r in rows:
            c = d.get(r['id']); ok = False
            if not isinstance(c, dict): continue
            if r.get('old') == '__s__': c['s'] = r['new']; ok = True
            for bl in c.get('bl') or []:
                for it in bl.get('it') or []:
                    ps = it.get('p') or []
                    for i, x in enumerate(ps):
                        if isinstance(x, str) and (x == r['old'] or x[:60] == r['old'][:60]): ps[i] = r['new']; ok = True
            for bl in c.get('bl') or []:
                for it in bl.get('it') or []:
                    if isinstance(it.get('p'), list): it['p'] = [x for x in it['p'] if x != '']   # 다른 문단에 합친 것은 지움
            if ok: _FFn += 1; c['_ff'] = 1   # 다시 쓴 카드: 뒤의 문법 이름 괄호 풀이(formgloss)를 건너뜀
            else: _FFmiss.append(r['id'])
        json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
print('원어 해설 다시 씀(formfix)', _FFn, '못 찾음', len(_FFmiss), _FFmiss[:5])
# 12-12 본문을 고친 뒤 카드 속 옛 인용을 새 본문 글자로 맞춤(notes7/quotesync.json: [옛, 새])
_QS = json.load(open(f'{R0}/notes7/quotesync.json')) if os.path.exists(f'{R0}/notes7/quotesync.json') else []
_qsn = 0
if _QS:
    for f in sorted(glob.glob(f'{APP}/bible/nt/*.json')):
        raw = open(f).read(); new = raw
        for a, b_ in _QS: new = new.replace(a, b_)
        if new != raw: _qsn += sum(raw.count(a) for a, _ in _QS); open(f, 'w').write(new)
print('옛 인용 맞춤(quotesync)', _qsn)
_shFF.rmtree(f'{R0}/notes7/ff/nt_pre', ignore_errors=True); _shFF.copytree(f'{APP}/bible/nt', f'{R0}/notes7/ff/nt_pre')
_spG = _iuS.spec_from_file_location('formgloss', f'{R0}/notes7/formgloss.py'); _fgG = _iuS.module_from_spec(_spG); _spG.loader.exec_module(_fgG)
print('문법 이름 풀이', _fgG.run(APP))   # 12-12 사용자: '칼 미완료'만 쓰지 말고 무슨 뜻인지
print('문단 나눔', _paP.run(APP))   # 12-12 사용자: 문단을 나눠 가독성 있게(MASTER 15절)
