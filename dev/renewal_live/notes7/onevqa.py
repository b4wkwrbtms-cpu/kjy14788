# 검증 묶음 검사. python3 notes7/onevqa.py ntv42001a
import json, os, re, sys
R = '/home/claude/renewal'; N = f'{R}/notes7'; sys.path.insert(0, N); fid = sys.argv[1]; import proseqa, srcqa
pk = json.load(open(f'{N}/nt/onev/{fid}.json')); b, c = pk['b'], pk['c']; err = []
def rows(k):
    p = f'{N}/nt/{k}/{fid}.jsonl'; o = []
    for i, l in enumerate(open(p) if os.path.exists(p) else [], 1):
        if l.strip():
            try: o.append(json.loads(l))
            except Exception as e: err.append(f'{k} {i}번째 줄 JSON 오류 {e}')
    return o
try: mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))
except Exception: mz = None
mz[c - 1]['v'] = [pk['본문'][str(i + 1)] for i in range(len(pk['본문']))]; proseqa._MZ[(f'{R}/app/bible', b)] = mz
V = rows('vlog'); got = {}
for r in V:
    got[r.get('n')] = r
    if r.get('verdict') not in ('맞음', '고침', '뺌'): err.append(f'판정 값 {r.get("n")}')
    if len(r.get('evidence') or '') < 8: err.append(f'근거 없음 {r.get("n")}')
    if r.get('verdict') in ('고침', '뺌') and r.get('무게') not in ('중대', '경미'): err.append(f'무게 없음 {r.get("n")}')
for t in pk['볼 것']:
    if t['n'] not in got: err.append(f'판정 빠짐 {t["n"]} [{t["문장"][:30]}]')
CF = rows('cfix')
for r in CF:
    cd = pk['카드'].get(r.get('id'))
    if cd is None: err.append(f'cfix 내 카드가 아님 {r.get("id")}'); continue
    if not r.get('old') or r['old'] not in json.dumps(cd, ensure_ascii=False).replace('\\n', '\n').replace('\\"', '"'): err.append(f'cfix old 가 카드에 없음 {r["id"]} [{(r.get("old") or "")[:30]}]')
    if r.get('new'): err += proseqa.check(r['new'], f'cfix {r["id"]}', b)
for r in rows('new'):
    if not r.get('link'): err.append('검증자는 새 카드를 쓰지 않아요'); continue
    if r.get('term') not in pk['본문'][str(r['v'])]: err.append(f'연결 term 이 본문에 없음 {r["v"]}')
    err += proseqa.check(r.get('why'), f'{r["v"]}절 연결 설명', b)
if any(r.get('verdict') in ('고침', '뺌') for r in V) and not (CF or rows('new') or rows('vn') or rows('src')): err.append('고침 판정인데 고친 줄이 없음')
if not os.path.exists(f'{N}/nt/log/{fid}.md'): err.append('기록(nt/log) 없음')
err += srcqa.check(fid)
for e in err: print('오류', e)
import collections
print(dict(collections.Counter(r.get('verdict') for r in V)), dict(collections.Counter(r.get('무게') for r in V if r.get('무게'))), '문장 고침', len(CF)); print('오류', len(err))
