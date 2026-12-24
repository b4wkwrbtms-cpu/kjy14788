# 장별 검증(ntv) 검사. 사용: python3 notes7/ntvqa.py ntv40_1_4
import json, os, re, sys, collections
R = '/home/claude/renewal'; fid = sys.argv[1]
pk = json.load(open(f'{R}/notes7/nt/vpk/{fid}.json'))
sys.path.insert(0, f'{R}/notes7')
import grko
err = []
HAPSHO = re.compile(r'(습니다|입니다|합니다|십시오|습니까)[.?!\"”]')
TC = re.compile(r'이 카드(는|로|가|에서)|제 판단|제 정리|제 추론|(?<!책 본문은 )확인하지 못했|읽지 못했')
J = re.compile(r'직접 셈|요약해 읽음|요약만|직접 인용 아님|Bible ?Hub|biblehub|Wikipedia|위키|he/\d|꾸러미|로컬|정리본|작업')


def rows(kind):
    p = f'{R}/notes7/nt/{kind}/{fid}.jsonl'; out = []
    if not os.path.exists(p): return out
    for i, l in enumerate(open(p)):
        if l.strip():
            try: out.append(json.loads(l))
            except Exception as e: err.append(f'{kind} {i + 1}번째 줄 JSON 오류 {e}')
    return out


def prose(p, where):
    for q in [s for s in (p or '').split('\n\n') if s.strip()]:
        if len(q) > 230: err.append(f'230자 넘는 문단 {where}')
        if HAPSHO.search(re.sub(r'[“‘][^”’]*[”’]', '', q)): err.append(f'합쇼체 {where}')
        if TC.search(q): err.append(f'작업 말 {where}')
        if grko.fix_para(q)[1]: err.append(f'헬라어에 한글 읽기 없음 {where}')


C = {x['id']: x for x in pk['카드']}
VL = rows('vlog'); CF = rows('cfix'); SRC = rows('src'); ADD = rows('add')
seen = collections.defaultdict(list)
for r in VL:
    if r.get('verdict') not in ('맞음', '고침', '뺌', '낮춤'): err.append(f'판정 값 이상 {r.get("id")} [{r.get("verdict")}]')
    if not (r.get('evidence') or '').strip(): err.append(f'근거 없음 {r.get("id")} [{(r.get("text") or "")[:20]}]')
    seen[r.get('id')].append(r)
fixed_ids = {r['id'] for r in CF} | {r['id'] for r in SRC} | {r['id'] for r in ADD}
for cid, x in C.items():
    got = ' '.join((r.get('text') or '') for r in seen.get(cid, []))
    for s in x['일반화 문장(반드시 원문 대조)']:
        if s[:25] not in got and s[:15] not in got: err.append(f'일반화 문장 판정 빠짐 {cid} [{s[:30]}]')
    for f in x['기계가 잡은 흠']:
        if not any(r.get('kind') == '흠' for r in seen.get(cid, [])): err.append(f'흠 판정 빠짐 {cid} [{f[:30]}]'); break
    if x['새 카드인가'] and not any(r.get('kind') == '새 카드' for r in seen.get(cid, [])): err.append(f'새 카드 판정 빠짐 {cid}')
    for r in seen.get(cid, []):
        if r.get('verdict') in ('고침', '뺌', '낮춤') and cid not in fixed_ids: err.append(f'고침 판정인데 고친 줄 없음 {cid} [{(r.get("text") or "")[:20]}]'); break
for r in CF:
    cd = (C.get(r.get('id')) or {}).get('카드 전문(지금 빌드)')
    if cd is None: err.append(f'cfix 범위 밖 카드 {r.get("id")}'); continue
    if r['old'] not in json.dumps(cd, ensure_ascii=False).replace('\\n', '\n'): err.append(f'cfix old 가 카드에 없음 {r["id"]} [{r["old"][:24]}]')
    if r.get('new'): prose(r['new'], f'cfix {r["id"]}')
for r in SRC:
    for e in r.get('src') or []:
        if not (isinstance(e, list) and len(e) == 2): err.append(f'src 꼴 이상 {r.get("id")}'); continue
        if J.search(e[0]): err.append(f'출처 줄에 작업 기록 {r["id"]} [{e[0][:30]}]')
for r in ADD:
    for i, p in enumerate(r.get('p') or []): prose(p, f'add {r.get("id")} {i + 1}')
if not os.path.exists(f'{R}/notes7/nt/log/{fid}.md'): err.append('요약(nt/log) 없음')
# MARKCHK 12-20
import glob as _g
for _f in _g.glob(f'/home/claude/renewal/notes7/nt/*/{sys.argv[1]}.jsonl'):
    if '/vlog/' in _f: continue
    for _l in open(_f):
        if re.search(r'"new": "[^"]*(?:\((?:문장|문단)[^)]{0,40}(?:삭제|지움|뺌)|삭제\)|또는 앱 안에서)', _l): err.append(f'고침 지시·표시 글이 독자 글에 들어감: {_l[:80]}')
for e in err[:80]: print('오류', e)
v = collections.Counter(r.get('verdict') for r in VL)
print(json.dumps({'판정': dict(v), '문장 고침': len(CF), '출처 바꿈': len(SRC), '문단 바꿈': len(ADD)}, ensure_ascii=False))
print('오류', len(err))
