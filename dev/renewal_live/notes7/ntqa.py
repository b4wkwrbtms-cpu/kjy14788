# 신약 장별 마무리 검사. 사용: python3 notes7/ntqa.py ntNNN
import json, os, re, sys, subprocess
R = '/home/claude/renewal'; fid = sys.argv[1]
pk = json.load(open(f'{R}/notes7/nt/pk/{fid}.json'))
NAMES = json.load(open(f'{R}/book_names.json'))
err = []


def rows(p):
    out = []
    if not os.path.exists(p): return out
    for i, l in enumerate(open(p)):
        if l.strip():
            try: out.append(json.loads(l))
            except Exception as e: err.append(f'{os.path.basename(p)} {i + 1}번째 줄 JSON 오류 {e}')
    return out


JARGON = re.compile(r'꾸러미|점검표|작업자|총괄|formfix|[a-z_]+\.py\b|우리 자료|이번 자료|요약 도구|\d차 검토|target|SBLGNT|MorphGNT|TBESG|OSHB')
VAGUE = re.compile(r'분포|자리가 뜻|자리 자체가 (말|뜻)|쓰인 자리가 (말|뜻|보여)|놓인 자리가 뜻')
HAPSHO = re.compile(r'(습니다|입니다|합니다|십시오|습니까|ㅂ니까)[.?!\"”]')


def prose(x, where):
    for p in [s.strip() for s in x.split('\n\n') if s.strip()]:
        if len(p) > 230: err.append(f'230자 넘는 문단 {where} ({len(p)}자) [{p[:20]}…]')
        if HAPSHO.search(re.sub(r'[“‘][^”’]*[”’]', '', p)): err.append(f'합쇼체 {where} [{p[:20]}…]')
        mv = VAGUE.search(p)
        if mv: err.append(f'뭉뚱그린 말(사실을 바로 쓰세요) {where} [{mv.group(0)}]')
        m = JARGON.search(p)
        if m: err.append(f'작업 말·자료 약칭 {where} [{m.group(0)}]')


# 1. 본문 고침 흉내 내기: sub → rev
text = {}; vn = {}
for ch in pk['chapters']:
    for v in ch['verses']:
        text[(ch['b'], ch['c'], v['v'])] = v['지금']
        vn[(ch['b'], ch['c'], v['v'])] = [n for n in v['절 풀이(이미 있음)'] if n.get('m') == '원어 수정' and n.get('now') and n['now'] in v['지금']]
SUB = rows(f'{R}/notes7/nt/sub/{fid}.jsonl'); REV = rows(f'{R}/notes7/nt/rev/{fid}.jsonl')
replaced = set()
for kind, rs in (('sub', SUB), ('rev', REV)):
    for r in rs:
        k = (r.get('b'), r.get('c'), r.get('v'))
        if k not in text: err.append(f'{kind} 맡은 장 밖의 절 {k}'); continue
        old, new = r.get('old') or '', r.get('new')
        if new is None or not old: err.append(f'{kind} old/new 없음 {k}'); continue
        if text[k].count(old) != 1: err.append(f'{kind} old 가 지금 본문에 정확히 한 번 있지 않음 {k} [{old[:20]}] ({text[k].count(old)}번)'); continue
        if '\n' in old: err.append(f'{kind} old 가 줄바꿈을 넘음 {k}')
        if kind == 'rev':
            for f in ('he', 'rd', 'gl', 'krv', 'why'):
                if not r.get(f): err.append(f'rev {f} 없음 {k}')
            w = r.get('why') or ''
            if '개역' not in w: err.append(f'rev why 에 개역한글 비교가 없음 {k}')
            if len(w) < 80: err.append(f'rev why 가 너무 짧음 {k} ({len(w)}자)')
            prose(w, f'rev {k}')
            for n in vn[k]:
                if old in n['now'] or n['now'] in old: replaced.add((k, n['now']))
        if HAPSHO.search(new) and not (r['b'] < 45 or r['b'] == 66 or r['b'] in (54, 55, 56)):
            pass
        text[k] = text[k].replace(old, new)
for k, ns in vn.items():
    for n in ns:
        if n['now'] not in text[k] and (k, n['now']) not in replaced:
            err.append(f'옛 절 풀이 글이 본문에서 사라짐(rev 로 내야 함) {k} [{n["now"][:20]}]')

# 말투 기준
for (b, c, v), t in text.items():
    out = re.sub(r'[“‘][^”’]*[”’]?', '', t) if '“' in t else t
    if 45 <= b <= 65 and b not in (54, 55, 56):
        if HAPSHO.search(out): err.append(f'서신 해요체 기준에 합쇼체 {NAMES[b - 1]} {c}:{v}')

# 2. 모든 절 기록
lg = f'{R}/notes7/nt/log/{fid}.md'
if not os.path.exists(lg): err.append('절마다 기록(log) 없음')
else:
    L = open(lg).read()
    for (b, c, v) in text:
        if not re.search(rf'(^|\D){c}:{v}(\D|$)|(^|\n)\s*[-*]?\s*{v}절', L): err.append(f'기록에 없는 절 {NAMES[b - 1]} {c}:{v}'); break

# 3. 카드 다시 쓰기: ffqa 를 그대로 씀
if pk['cards']:
    os.makedirs(f'{R}/notes7/ff/pk', exist_ok=True)
    json.dump({'id': fid, 'cards': pk['cards']}, open(f'{R}/notes7/ff/pk/{fid}.json', 'w'), ensure_ascii=False)
    o = subprocess.run(['python3', f'{R}/notes7/ffqa.py', fid], capture_output=True, text=True).stdout
    for l in o.splitlines():
        if l.startswith(' - '): err.append('카드: ' + l[3:])

# 4. 고침 요청·새 카드
PRE = {}
def pre_card(cid):
    for f in sorted(os.listdir(f'{R}/notes7/ff/nt_pre')):
        if f not in PRE: PRE[f] = json.load(open(f'{R}/notes7/ff/nt_pre/{f}'))
        if cid in PRE[f]: return json.dumps(PRE[f][cid], ensure_ascii=False)
    return None
for r in rows(f'{R}/notes7/nt/cfix/{fid}.jsonl'):
    if not (r.get('id') and r.get('old') and 'new' in r): err.append(f'cfix 칸 빠짐 {r.get("id")}'); continue
    pc = pre_card(r['id'])
    if pc is None: err.append(f'cfix 카드가 없음 {r["id"]}')
    elif json.dumps(r['old'], ensure_ascii=False)[1:-1] not in pc: err.append(f'cfix old 가 바탕 카드 글에 없음 {r["id"]} [{r["old"][:20]}] — card.py --pre 로 본 글에서 잡으세요')
NEW = rows(f'{R}/notes7/nt/new/{fid}.jsonl')
for r in NEW:
    k = (r.get('b'), r.get('c'), r.get('v'))
    if k not in text: err.append(f'new 맡은 장 밖의 절 {k}'); continue
    if not r.get('term') or r['term'] not in text[k].replace('\n', ' ') and r['term'] not in text[k]: err.append(f'new term 이 (고친 뒤) 본문에 없음 {k} [{r.get("term")}]')
    if r.get('link'):
        if not r.get('why'): err.append(f'연결 why 없음 {k}')
        else: prose(r['why'], f'연결 {k}')
        continue
    c = r.get('card') or {}
    for f in ('k', 't', 's', 'bl', 'src'):
        if not c.get(f): err.append(f'새 카드 {f} 없음 {k}')
    if len(c.get('s') or '') > 320: err.append(f'새 카드 요약 320자 넘음 {k}')
    ps = [p for bl in c.get('bl') or [] for it in bl.get('it') or [] for p in it.get('p') or []]
    for p in ps: prose(p, f'새 카드 {k}')
    if c.get('k') == 'hebrew':
        allx = ' '.join(ps)
        if '개역' not in allx: err.append(f'새 원어 카드에 개역 비교 없음 {k}')
        if '설교' not in allx: err.append(f'새 원어 카드에 설교 단계 없음 {k}')

# 5. 인용 대조 (고친 뒤 본문 기준, 같은 책은 책 이름 없이 (장:절)도 확인)
AB = {'마': 40, '막': 41, '눅': 42, '요': 43, '행': 44, '롬': 45, '고전': 46, '고후': 47, '갈': 48, '엡': 49, '빌': 50, '골': 51, '살전': 52, '살후': 53, '딤전': 54, '딤후': 55, '딛': 56, '몬': 57, '히': 58, '약': 59, '벧전': 60, '벧후': 61, '요일': 62, '요이': 63, '요삼': 64, '유': 65, '계': 66}
AB.update({n: i + 1 for i, n in enumerate(NAMES)})
cache = {}
def vt(b, c, v):
    if (b, c, v) in text: return text[(b, c, v)]
    if b not in cache: cache[b] = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
    try: return cache[b][c - 1]['v'][v - 1]
    except Exception: return ''
sq = lambda z: re.sub(r'\s+', '', re.sub(r'\([^)]{1,30}\)', '', z))
texts = [(r.get('b'), r.get('new') or '') for r in rows(f'{R}/notes7/formfix/{fid}.jsonl')]
texts += [(r.get('b'), ' '.join(p for bl in (r.get('card') or {}).get('bl') or [] for it in bl.get('it') or [] for p in it.get('p') or [])) for r in NEW]
texts += [(r.get('b'), r.get('why') or '') for r in REV]
for b0, t in texts:
    for m in re.finditer(r'[“‘]([^’”‘“]{6,200})[’”]\s?\((?:([가-힣]{1,5}) )?(\d+):(\d+)(?:[–-](\d+))?\)', t):
        q, bk, c, v, v2 = m.groups()
        pre = t[max(0, m.start() - 12):m.start()]
        if '개역' in pre: continue
        b = AB.get(bk) if bk else b0
        if not b: continue
        tx = ' '.join(vt(b, int(c), x) for x in range(int(v), int(v2 or v) + 1))
        for seg in re.split(r'\s*…\s*', q):
            seg = seg.strip(' .,?!')
            if len(seg) >= 4 and sq(seg) not in sq(tx): err.append(f'인용이 본문과 다름 ({bk or NAMES[b - 1]} {c}:{v}) [{seg[:24]}]'); break

print(json.dumps({'절': len(text), 'rev': len(REV), 'sub': len(SUB), '카드 다시 씀': len({r.get("id") for r in rows(f"{R}/notes7/formfix/{fid}.jsonl")}),
                  '새 카드': sum(1 for r in NEW if not r.get('link')), '연결': sum(1 for r in NEW if r.get('link'))}, ensure_ascii=False))
print('오류', len(err)); [print(' -', e) for e in err[:50]]
