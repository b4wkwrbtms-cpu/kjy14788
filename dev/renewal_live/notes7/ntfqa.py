# 신약 카드 마감 정리 검사. 사용: python3 notes7/ntfqa.py ntf40_1_4
import json, os, re, sys, collections
R = '/home/claude/renewal'; fid = sys.argv[1]
pk = json.load(open(f'{R}/notes7/nt/fpk/{fid}.json'))
sys.path.insert(0, f'{R}/notes7')
import grko, anon
err = []
J = re.compile(r'직접 셈|요약해 읽음|요약만|직접 인용 아님|확인|STEPBible|MorphGNT|Bible ?Hub|biblehub|Wikipedia|위키|he/\d|\bbin\b|꾸러미|로컬|정리본|작업|preceptaustin|podscripts')
HAPSHO = re.compile(r'(습니다|입니다|합니다|십시오|습니까)[.?!\"”]')
TC = re.compile(r'이 카드(는|로|가|에서)|이 카드를 (보면|통해)')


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
        if len(q) > 230: err.append(f'230자 넘는 문단 {where} ({len(q)}자)')
        if HAPSHO.search(re.sub(r'[“‘][^”’]*[”’]', '', q)): err.append(f'합쇼체 {where}')
        if TC.search(q): err.append(f'작업 말 남음 {where}')
        if grko.fix_para(q)[1]: err.append(f'헬라어에 한글 읽기 없음 {where}')
        for a in anon.find(q): err.append(f'누구인지 없는 남의 말 {where}: {a[:50]}')


C = {x['id']: x for x in pk['카드']}
SRC = {r['id']: r for r in rows('src')}
CF = rows('cfix'); ADD = rows('add')
for r in SRC.values():
    if r['id'] not in C: err.append(f'src 범위 밖 카드 {r["id"]}')
    for e in r.get('src') or []:
        if not (isinstance(e, list) and len(e) == 2): err.append(f'src 꼴 [글, 주소] 아님 {r["id"]}'); continue
        if J.search(e[0]): err.append(f'출처 줄에 작업 기록 남음 {r["id"]} [{e[0][:40]}]')
        if e[1] and not str(e[1]).startswith('http'): err.append(f'주소 칸이 주소 아님 {r["id"]}')
for r in CF:
    cd = (C.get(r.get('id')) or {}).get('카드')
    if cd is None: err.append(f'cfix 범위 밖 카드 {r.get("id")}'); continue
    if r['old'] not in json.dumps(cd, ensure_ascii=False).replace('\\n', '\n'): err.append(f'cfix old 가 카드에 없음 {r["id"]} [{r["old"][:24]}]')
    if r.get('new'): prose(r['new'], f'cfix {r["id"]}')
for r in ADD:
    if r.get('id') not in C: err.append(f'add 범위 밖 카드 {r.get("id")}')
    for i, p in enumerate(r.get('p') or []): prose(p, f'add {r["id"]} {r.get("h")} {i + 1}')
# 흠이 남았는지
for cid, x in C.items():
    kinds = collections.Counter(f[0] for f in x['흠'])
    if kinds.get('출처 줄') and cid not in SRC: err.append(f'출처 줄 흠 처리 안 함 {cid}')
    if kinds.get('작업 말'):
        n = sum(1 for r in CF if r['id'] == cid) + sum(1 for r in ADD if r['id'] == cid and r.get('mode') == 'replace')
        if n == 0: err.append(f'작업 말 처리 안 함 {cid}')
    if kinds.get('설교 단계 없음') and not any(r['id'] == cid and r.get('h') == '본문 해설' for r in ADD): err.append(f'설교 단계 보태지 않음 {cid}')
    if kinds.get('이어지는 물음이 물음 꼴 아님') and not any(r['id'] == cid and r.get('h') == '이어지는 물음' for r in ADD): err.append(f'이어지는 물음 처리 안 함 {cid}')
if not os.path.exists(f'{R}/notes7/nt/log/{fid}.md'): err.append('기록(nt/log) 없음')
# MARKCHK 12-20: 고침 지시·표시 글이 독자 글로 들어가는 것 막기
import glob as _g
for _f in _g.glob(f'/home/claude/renewal/notes7/nt/*/{sys.argv[1]}.jsonl'):
    for _l in open(_f):
        if re.search(r'\((?:문장|문단)[^)]{0,40}(?:삭제|지움|뺌)|삭제\)|또는 앱 안에서|TODO|여기에 넣|\[고침', _l): err.append(f'고침 지시·표시 글이 독자 글에 들어감 {_f.split("/")[-2]}: {_l[:80]}')
sys.path.insert(0, '/home/claude/renewal/notes7'); import srcqa; err += srcqa.check(sys.argv[1])   # 12-24 위키백과·안 펴 본 책 금지
for e in err: print('오류', e)
print(json.dumps({'출처 바꾼 카드': len(SRC), '문장 고침': len(CF), '문단 보탬·바꿈': len(ADD)}, ensure_ascii=False))
print('오류', len(err))
