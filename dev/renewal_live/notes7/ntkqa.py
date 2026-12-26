# 신약 보강(ntk) 검사. 사용: python3 notes7/ntkqa.py ntk40009
import json, os, re, sys, glob, collections
R = '/home/claude/renewal'; fid = sys.argv[1]
pk = json.load(open(f'{R}/notes7/nt/kpk/{fid}.json'))
b, c = pk['b'], pk['c']
err = []; warn = []
sys.argv = [sys.argv[0], '__none__']
sys.path.insert(0, f'{R}/notes7')
JARGON = re.compile(r'직접 셈|꾸러미|점검표|작업자|총괄|formfix|[a-z_]+\.py\b|우리 자료|이번 자료|요약 도구|target|SBLGNT|MorphGNT|STEPBible|Bible ?Hub|위키(?!백과에 정리된 내용이고)|블로그|사이트|(?<!책 본문은 )확인하지 못했|확인 못 했|이번에 (읽|확인)|읽은 (요약|주석|페이지|자료)|이 카드가 (읽|확인)|이 카드는|제 추론|private|pages/|\.txt|\.pdf')
VAGUE = re.compile(r'분포|자리가 뜻|자리 자체가 (말|뜻)|쓰인 자리가 (말|뜻|보여)|놓인 자리가 뜻')
HAPSHO = re.compile(r'(습니다|입니다|합니다|십시오|습니까|ㅂ니까)[.?!\"”]')
FORM = re.compile(r'(?<![가-힣])(미완료|아오리스트|부정과거|과거완료|현재완료|중간태|수동태|가정법|희구법|명령법|직설법|현재 분사|분사|부정사)')
HS = ['시제·문법이 보여 주는 의미', '실제 용례와 당시 배경', '성경 전체에서 이어지는 흐름', '그리스도에게 이어지는 길', '이어지는 물음', '다른 해석과 판단 근거', '설교자·주석가의 관점']
KCODES = {f'K{i}' for i in range(1, 14)}


def rows(kind):
    p = f'{R}/notes7/nt/{kind}/{fid}.jsonl' if kind != 'rashi' else f'{R}/notes7/rashi/{fid}.jsonl'
    out = []
    if not os.path.exists(p): return out
    for i, l in enumerate(open(p)):
        if l.strip():
            try: out.append(json.loads(l))
            except Exception as e: err.append(f'{kind} {i + 1}번째 줄 JSON 오류 {e}')
    return out


def prose(p, where):
    p = (p or '').strip()
    if not p: err.append(f'빈 문단 {where}'); return
    import grko
    if grko.fix_para(p)[1]: err.append(f'헬라어에 한글 읽기 없음 {where} — 읽기(헬라어) 꼴로 [{p[:24]}…]')
    for q in [s for s in p.split('\n\n') if s.strip()]:
        if len(q) > 230: err.append(f'230자 넘는 문단 {where} ({len(q)}자) [{q[:20]}…]')
        if HAPSHO.search(re.sub(r'[“‘][^”’]*[”’]', '', q)): err.append(f'합쇼체 {where} [{q[:20]}…]')
        m = JARGON.search(q)
        if m: err.append(f'작업 말 {where} [{m.group(0)}]')
        m = VAGUE.search(q)
        if m: err.append(f'뭉뚱그린 말 {where} [{m.group(0)}]')
        if FORM.search(q) and not re.search(r'꼴|뜻|그려|보는|그래서|라는|말해|나타내', q): err.append(f'형태 이름만 있는 문단 {where} [{q[:24]}…]')
        if '켈러' in q:
            for m in re.finditer(r'[“‘"]([^”’"]{16,})[”’"]', q): err.append(f'켈러 문단 따옴표 15자 넘음 {where} [{m.group(1)[:20]}…]')


text = {v['v']: v['지금'] for v in pk['verses']}
own = pk['이 장 카드 전문']
ALL = {}
for f in glob.glob(f'{R}/app/bible/nt/*.json'): ALL.update(json.load(open(f)))
linked = {(v['v'], cd['id']) for v in pk['verses'] for cd in v['밑줄 카드']}
NEW = rows('new'); newterms = set()
for r in NEW:
    k = (r.get('b'), r.get('c'), r.get('v'))
    if k[:2] != (b, c): err.append(f'new 맡은 장 밖 {k}'); continue
    if r.get('term', '') not in text.get(r['v'], ''): err.append(f'new term 이 본문에 없음 {k} [{r.get("term")}]')
    if r.get('link'):
        if str(r['link']).startswith('new:'):
            _, nv, nt_ = r['link'].split(':', 2)
            import glob as _g
            SIB = [json.loads(l) for f in _g.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nt/new', fid[:8] + '*.jsonl')) for l in open(f) if l.strip()]   # 12-26 같은 장의 다른 부분 카드로도 이을 수 있음
            if not any((not x.get('link')) and x['v'] == int(nv) and x['term'] == nt_ for x in NEW + SIB): err.append(f'new link 새 카드 없음 {r["link"]}')
        elif r['link'] not in ALL: err.append(f'new link 카드 없음 {r["link"]}')
        if r.get('why'): prose(r['why'], f'연결 설명 {k}')
        continue
    newterms.add((r['v'], r['term'])); cd = r.get('card') or {}
    for f in ('k', 't', 's', 'bl', 'src'):
        if not cd.get(f) and not (f == 'bl' and not cd.get('tm')): err.append(f'새 카드 {f} 없음 {k}')
    if len(cd.get('s', '')) > 320: err.append(f'새 카드 요점 320자 넘음 {k}')
    for sec in cd.get('bl') or []:
        if sec.get('s') not in ('본문 해설', '더 깊이 읽기'): err.append(f'새 카드 묶음 이름 {sec.get("s")} {k}')
        for it in sec.get('it') or []:
            if sec.get('s') == '더 깊이 읽기' and it.get('h') not in HS: err.append(f'새 카드 소제목 "{it.get("h")}" 은 목록에 없음 {k}')
            for i, p in enumerate(it.get('p') or []): prose(p, f'새 카드 {k} {it.get("h", "본문")} {i + 1}')


def card_ok(cid, v=None):
    if cid.startswith('new:'): return (v, cid[4:]) in newterms
    return cid in ALL


ADD = rows('add'); addh = collections.defaultdict(set)
for r in ADD:
    cid = r.get('id', '')
    if not card_ok(cid, r.get('v')): err.append(f'add 카드 없음 {cid}'); continue
    h = r.get('h')
    if h not in HS + ['본문 해설']: err.append(f'add 소제목 "{h}" 은 목록에 없음 ({cid})')
    if r.get('mode') not in ('new', 'append', 'replace'): err.append(f'add mode 없음 ({cid} {h})')
    ps = r.get('p') or []
    if not ps: err.append(f'add 문단 없음 ({cid} {h})')
    for i, p in enumerate(ps): prose(p, f'add {cid} {h} {i + 1}')
    if h == '이어지는 물음' and r.get('mode') in ('new', 'replace') and ps and not re.search(r'\?[”’]?$', ps[0].split('\n\n')[0].split('. ')[0].strip()) and '?' not in ps[0][:200]:
        err.append(f'이어지는 물음 첫 문장이 독자의 물음(?)이 아님 ({cid})')
    addh[cid].add(h)

CF = rows('cfix')
for r in CF:
    cid = r.get('id', ''); cd = ALL.get(cid)
    if cd is None: err.append(f'cfix 카드 없음 {cid}'); continue
    if not r.get('old') or r.get('new') is None: err.append(f'cfix old/new 없음 {cid}'); continue
    if r['old'] not in json.dumps(cd, ensure_ascii=False).replace('\\n', '\n'): err.append(f'cfix old 가 지금 카드에 없음 {cid} [{r["old"][:24]}]')
    if r['new']: prose(r['new'], f'cfix {cid}')

KP = rows('kp'); kpv = collections.defaultdict(list); kcount = collections.Counter()
for r in KP:
    if (r.get('b'), r.get('c')) != (b, c): err.append(f'kp 맡은 장 밖 {r}'); continue
    t = r.get('t', '')
    codes = [x.strip() for x in t.split(',') if x.strip()]
    if not codes or any(x not in KCODES for x in codes): err.append(f'kp 코드 이상 {r["v"]} [{t}]')
    if not card_ok(r.get('card', ''), r.get('v')): err.append(f'kp 카드 없음 {r["v"]} [{r.get("card")}]')
    elif not r['card'].startswith('new:') and (r['v'], r['card']) not in linked and not any(x.get('link') == r['card'] and x['v'] == r['v'] for x in NEW):
        err.append(f'kp 카드가 그 절에 붙어 있지 않음 {r["v"]} [{r["card"]}] — nt/new 에 연결 줄도 내요')
    if not (r.get('why') or '').strip(): err.append(f'kp why 없음 {r["v"]}')
    else: prose(r['why'], f'kp why {r["v"]}')
    kpv[r['v']].append(r); kcount.update(codes)

CHK = []
p = f'{R}/notes7/nt/check/{fid}.json'
if not os.path.exists(p): err.append('점검표 없음')
else:
    try: CHK = json.load(open(p))
    except Exception as e: err.append(f'점검표 JSON 오류 {e}')
seen = {x.get('v') for x in CHK}
miss = [v for v in text if v not in seen]
if miss: err.append(f'점검표에 빠진 절 {miss}')
nitem = collections.Counter()
for x in CHK:
    for it in x.get('items') or []:
        nitem[it.get('type')] += 1
        if not it.get('handle'): err.append(f'점검표 handle 없음 {x.get("v")} [{it.get("term")}]')
        if it.get('kp') and x.get('v') not in kpv: err.append(f'점검표에 켈러 지점({it["kp"]})인데 kp 줄 없음 {x.get("v")}')
        if it.get('type') in ('켈러',) and not it.get('kp'): err.append(f'점검표 켈러 항목에 kp 코드 없음 {x.get("v")}')

SA = rows('srcadd'); sadd = collections.defaultdict(list)
for r in SA:
    if not card_ok(r.get('id', ''), r.get('v')): err.append(f'srcadd 카드 없음 {r.get("id")}')
    for e in r.get('add') or []:
        if not isinstance(e, list) or len(e) != 2: err.append(f'srcadd 꼴 [글, 주소] 아님 {r.get("id")}')
        else:
            sadd[r['id']].append(e[0])
            if JARGON.search(e[0]) or re.search(r'요약|직접 인용 아님|확인', e[0]): err.append(f'출처에 작업 기록 {r["id"]} [{e[0][:30]}]')


def src_text(cid):
    cd = ALL.get(cid) or next((x['card'] for x in NEW if not x.get('link') and f'new:{x["term"]}' == cid), {})
    return ' '.join(str(x[0]) for x in (cd.get('src') or []) if x) + ' ' + ' '.join(sadd.get(cid, []))


for cid, hs in addh.items():
    txt = ' '.join(p for r in ADD if r['id'] == cid for p in r['p'])
    st = src_text(cid)
    if '성경 전체에서 이어지는 흐름' in hs and 'IVP 성경신학사전 「' not in st: err.append(f'IVP 단락을 넣었는데 출처에 IVP 성경신학사전 「항목」 없음 {cid}')
    for nm in ('켈러', '장진명', '유기성', '스펄전', '로이드존스'):
        if nm in txt and nm not in st and not (nm == '로이드존스' and '로이드 존스' in st): err.append(f'{nm}을(를) 썼는데 출처 칸에 없음 {cid}')
for r in NEW:
    if r.get('link'): continue
    cd = r['card']; txt = json.dumps(cd.get('bl'), ensure_ascii=False); st = ' '.join(str(x[0]) for x in cd.get('src') or [])
    for nm in ('IVP', '켈러', '장진명', '유기성', '스펄전'):
        if nm in txt and nm not in st: err.append(f'새 카드에서 {nm}을(를) 썼는데 출처 칸에 없음 {r["v"]}')

SUB = rows('sub')
for r in SUB:
    v = r.get('v')
    if (r.get('b'), r.get('c')) != (b, c) or v not in text: err.append(f'sub 맡은 장 밖 {r}'); continue
    if text[v].count(r.get('old', '\0')) != 1: err.append(f'sub old 가 본문에 정확히 한 번 있지 않음 {v} [{r.get("old")}]')
    if '괄호' not in (r.get('why') or ''): continue   # 12-26 다듬기 sub(괄호 풀이가 아님)
    m = re.search(r'\(([^)]*)\)', r.get('new', ''))
    if not m: err.append(f'sub 괄호 풀이가 아님 {v}')
    elif len(m.group(1)) > 14: err.append(f'괄호 풀이 14자 넘음 {v} [{m.group(1)}]')

for r in rows('rashi'):
    if not r.get('need'): err.append('rashi need 없음')

if not os.path.exists(f'{R}/notes7/nt/log/{fid}.md'): err.append('기록(nt/log) 없음')
# 원어 카드에 설교 단계(⑥)가 있는지 — 이 장 카드
for cid, cd in own.items():
    body = ' '.join(p for sec in cd.get('bl') or [] if sec['s'] == '본문 해설' for it in sec['it'] for p in it.get('p') or [])
    body += ' '.join(p for r in ADD if r['id'] == cid and r.get('h') == '본문 해설' for p in r['p'])
    body += ' '.join(r['new'] for r in CF if r['id'] == cid)
    if cd.get('k') == 'hebrew' and not re.search(r'설교|삶|오늘 우리|우리에게|듣는 사람', body): warn.append(f'원어 카드 본문 해설에 설교 단계(⑥) 없음 {cid}')

# 본문 인용 대조(이 장): ‘…’(마 C:V) 또는 ‘…’(C:V)
sqz = lambda z: re.sub(r'[\s·,.?!‘’“”]+', '', re.sub(r'\([^)]{1,40}\)', '', z))
MZ = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
alltext = [p for r in ADD for p in r.get('p') or []] + [r['new'] for r in CF if r.get('new')] + \
          [p for r in NEW if not r.get('link') for sec in r['card'].get('bl') or [] for it in sec.get('it') or [] for p in it.get('p') or []]
SUBN = {r['v']: (r['old'], r['new']) for r in rows('sub')}
for p in alltext:
    for m in re.finditer(r'[‘“]([^’”‘“]{6,200})[’”]\s?\((?:(마) )?(\d+):(\d+)(?:[–-](\d+))?\)', p):
        qq, bk, ch, v, v2 = m.groups(); ch, v = int(ch), int(v)
        if '개역' in p[max(0, m.start() - 14):m.start()]: continue
        if bk is None and b != 40: continue
        try: tx = ' '.join(MZ[ch - 1]['v'][x - 1] for x in range(v, int(v2 or v) + 1))
        except Exception: continue
        for seg in re.split(r'\s*…\s*', qq):
            seg = seg.strip()
            if len(sqz(seg)) >= 4 and sqz(seg) not in sqz(tx): err.append(f'본문 인용이 지금 본문과 다름 {ch}:{v} [{seg[:30]}] — 줄여 인용하면 … 를 써요'); break
# 12-20 추가: 쓰는 단계에서 잡을 것 — 출처 칸에 없는 이름, 누구인지 없는 인용·전해 들은 말투, 근거 없는 일반화
NAMES = ['칼뱅', '루터', '웨슬리', '스펄전', '켈러', '로이드존스', '매튜 헨리', '아우구스티누스', '크리소스토모스', '크리소스토무스', '아퀴나스', '마이어', '메이어', '벵겔', '반스', '엘리콧', '예레미아스', '버미스', '히에로니무스', '오리게네스', '이레네우스', '테르툴리아누스', '본회퍼', '매클래런', '카슨', '프랜스', '키너', '풀핏', '제이미슨', '벤슨', '클라크', '아타나시우스', '유스티누스', '유세비우스', '안셀무스', '오웬', '츠빙글리', '베자', '장진명', '유기성', '슈바이처']
HEAR2 = re.compile(r'설교도 있어요|설교자도 있어요|주석가들도|학자들은|학자들도|했다고 해요|한다고 해요|라고들 해요')
GEN2 = re.compile(r'모두|언제나|항상|같은 꼴|유일|오직|한 번도|번 모두|에만 나와|에만 쓰|만 쓰여|만 쓰였|써 왔|결코')
def srcs_of(cid):
    cd = ALL.get(cid) or next((x['card'] for x in NEW if not x.get('link') and f'new:{x["term"]}' == cid), {})
    return ' '.join(str(x[0]) for x in (cd.get('src') or [])) + ' ' + ' '.join(sadd.get(cid, []))
pieces = [(r['id'], p) for r in ADD for p in r.get('p') or []] + [(r['id'], r['new']) for r in CF if r.get('new')] + \
         [(f'new:{r["term"]}', p) for r in NEW if not r.get('link') for sec in r['card'].get('bl') or [] for it in sec.get('it') or [] for p in it.get('p') or []]
for cid, p in pieces:
    st = srcs_of(cid)
    for n in NAMES:
        if re.search(r'(?<![가-힣])' + re.escape(n) + r'(?=[은는이가의도와과,·\s])', p) and n not in st: err.append(f'{n} 이름을 썼는데 출처 칸에 없음 {cid}')
    import anon as _anon
    for _s in _anon.find(p): err.append(f'누구인지 없는 남의 말 {cid} [{_s[:50]}] — 확인한 이름(출처 칸에도)으로 밝히거나, 본문 근거를 대고 "~로 읽을 수 있어요"로, 아니면 빼요')
    m = HEAR2.search(p)
    if m: err.append(f'누구인지 없는 인용·전해 들은 말투 {cid} [{p[max(0, m.start() - 20):m.end()]}] — 누구인지(출처 포함) 밝히거나 빼요')
    for sent in re.split(r'(?<=[.?!])\s+', p):
        if GEN2.search(sent) and not re.search(r'\d+:\d+|\d+번|\d+회', sent):
            warn.append(f'일반화 문장에 근거(장:절·횟수)가 없음 {cid} [{sent[:40]}] — 원문으로 확인했으면 근거를 붙여요')
# MARKCHK 12-20: 고침 지시·표시 글이 독자 글로 들어가는 것 막기
import glob as _g
for _f in _g.glob(f'/home/claude/renewal/notes7/nt/*/{fid}.jsonl'):
    for _l in open(_f):
        if re.search(r'\((?:문장|문단)[^)]{0,40}(?:삭제|지움|뺌)|삭제\)|또는 앱 안에서|TODO|여기에 넣|\[고침', _l): err.append(f'고침 지시·표시 글이 독자 글에 들어감 {_f.split("/")[-2]}: {_l[:80]}')
sys.path.insert(0, '/home/claude/renewal/notes7'); import ulqa   # 12-24 밑줄이 독자의 물음에 답하는가
_e, _w = ulqa.check(fid); err += _e; warn += _w
sys.path.insert(0, '/home/claude/renewal/notes7'); import srcqa; err += srcqa.check(fid)   # 12-24 위키백과·안 펴 본 책 금지
for e in err: print('오류', e)
for w in warn: print('살펴볼 것', w)
print(json.dumps({'점검 항목': dict(nitem), '켈러 지점': dict(kcount), '보탠 문단 줄': len(ADD), '문장 고침': len(CF), '새 카드': sum(1 for r in NEW if not r.get('link')),
                  '연결': sum(1 for r in NEW if r.get('link')), '출처 더함': len(SA), '괄호 풀이': len(SUB),
                  'IVP 단락': sum(1 for r in ADD if r.get('h') == '성경 전체에서 이어지는 흐름'), '이어지는 물음': sum(1 for r in ADD if r.get('h') == '이어지는 물음')}, ensure_ascii=False))
print('오류', len(err))
