# 12-19 작업 환경 복구 뒤의 빌드: 처음부터 다시 짓는 mkapp 대신, 57n 배포본 위에 그 뒤의 작업을 덧입힌다.
# (12-19 서버 교체로 2·3차 번역 검토 원본 등 mkapp 입력 일부가 사라져 처음부터 다시 지을 수 없음)
#
# 바탕(고정):  base57n/bible/   = 57n 배포본(mz, x, krv, he, smt …)
#             notes7/ff/nt_pre/ = 57n 빌드의 formfix 단계 직후 카드(문법 풀이·문단 나눔 전)
# 덧입힘(매번 처음부터 다시 적용, 그래서 몇 번 돌려도 결과가 같음):
#   1. notes7/cardfix2/*.jsonl   {id, old, new}            카드 속 문장 고침
#   2. notes7/formfix/ffNNN.jsonl (done 이면서 baked 아닌 묶음) {id, old, new}  원어 해설 여섯 단계 다시 쓰기
#   3. notes7/quotesync.json     [옛, 새]                   카드 속 옛 본문 인용 맞춤
#   4. formgloss(문법 이름 괄호 풀이, 다시 쓴 카드는 건너뜀)
#   5. notes7/subfix2.jsonl      {b,c,v,old,new}            본문 표기만 고침(절 풀이 없음)
#   6. rev4/out2/*.jsonl         {b,c,v,old,new,he,rd,gl,krv,why}  원어 근거 본문 고침 + 절 풀이(개역과 다른 곳) 추가
#   7. forms(원어 형태 fm), para(문단 나눔)
# 사용: python3 tools/overlay.py [--check]   (--check: 덧입힐 것 없이 돌려 배포본과 같은지 확인)
import json, os, glob, shutil, sys, re, importlib.util
R = '/home/claude/renewal'; BASE = f'{R}/base57n/bible'; NTPRE = f'{R}/notes7/ff/nt_pre'
APP = os.environ.get('OVERLAY_OUT', f'{R}/app'); OUTB = f'{APP}/bible'
CHECK = '--check' in sys.argv

def mod(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def rows(pattern):
    out = []
    for f in sorted(glob.glob(pattern)):
        for l in open(f):
            if l.strip(): out.append(json.loads(l))
    return out

log = {}
# 0. 바탕 깔기
shutil.rmtree(OUTB, ignore_errors=True)
shutil.copytree(BASE, OUTB)
shutil.rmtree(f'{OUTB}/nt'); shutil.copytree(NTPRE, f'{OUTB}/nt')

def each_nt(fn):
    for f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
        d = json.load(open(f)); ch = fn(d)
        if ch: json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))

def str_replace_in(obj, old, new):
    """카드 안 모든 문자열에서 old 를 new 로(첫 번째 맞는 문자열 하나)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and old in v: obj[k] = v.replace(old, new, 1); return True
            if isinstance(v, (dict, list)) and str_replace_in(v, old, new): return True
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, str) and old in v: obj[i] = v.replace(old, new, 1); return True
            if isinstance(v, (dict, list)) and str_replace_in(v, old, new): return True
    return False

if not CHECK:
    # 1. cardfix2
    CF = rows(f'{R}/notes7/cardfix2/*.jsonl'); hit = set()
    def _cf(d):
        ch = False
        for i, r in enumerate(CF):
            c = d.get(r['id'])
            if isinstance(c, dict) and str_replace_in(c, r['old'], r['new']): hit.add(i); ch = True
        return ch
    each_nt(_cf)
    log['카드 문장 고침(cardfix2)'] = f'{len(hit)}/{len(CF)}'
    if len(hit) < len(CF): log['cardfix2 못 찾음'] = [CF[i]['id'] for i in range(len(CF)) if i not in hit][:10]

    # 2. formfix (done − baked)
    done = set(json.load(open(f'{R}/notes7/ff/done.json')))
    baked = set(json.load(open(f'{R}/notes7/ff/baked.json')))
    FF = [r for b in sorted(done - baked) for r in rows(f'{R}/notes7/formfix/{b}.jsonl')]
    ok = set(); seen_card = set()
    def _ff(d):
        ch = False
        for i, r in enumerate(FF):
            c = d.get(r['id'])
            if not isinstance(c, dict): continue
            got = False
            if r.get('old') == '__s__': c['s'] = r['new']; got = True
            for bl in c.get('bl') or []:
                for it in bl.get('it') or []:
                    ps = it.get('p') or []
                    for k, x in enumerate(ps):
                        if isinstance(x, str) and (x == r['old'] or x[:60] == r['old'][:60]): ps[k] = r['new']; got = True
            if got:
                ok.add(i); c['_ff'] = 1; ch = True
                for bl in c.get('bl') or []:
                    for it in bl.get('it') or []:
                        if isinstance(it.get('p'), list): it['p'] = [x for x in it['p'] if x != '']
        return ch
    each_nt(_ff)
    log['원어 해설 다시 씀(formfix)'] = f'{len(ok)}/{len(FF)} 줄, 묶음 {sorted(done - baked)}'
    miss = [FF[i]['id'] for i in range(len(FF)) if i not in ok]
    if miss: log['formfix 못 찾음'] = miss[:10]

# 3. quotesync (바탕 nt_pre 에 이미 들어간 것도 있으나 옛→새 치환이라 다시 해도 같음)
QS = json.load(open(f'{R}/notes7/quotesync.json'))
n_qs = 0
for f in sorted(glob.glob(f'{OUTB}/nt/*.json')):
    raw = open(f).read(); new = raw
    for a, b_ in QS: new = new.replace(a, b_)
    if new != raw: n_qs += sum(raw.count(a) for a, _ in QS); open(f, 'w').write(new)
log['옛 인용 맞춤(quotesync)'] = n_qs

# 4. formgloss
FG = mod('formgloss', f'{R}/notes7/formgloss.py'); log['문법 이름 풀이'] = FG.run(APP)

# 5·6. 본문 고침
changed_verses = []
if not CHECK:
    MZ = {}
    def mz(b):
        if b not in MZ: MZ[b] = json.load(open(f'{OUTB}/mz/{b:02d}.json'))
        return MZ[b]
    XX = {}
    def xx(b):
        if b not in XX: XX[b] = json.load(open(f'{OUTB}/x/{b:02d}.json'))
        return XX[b]
    bad = []
    for r in rows(f'{R}/notes7/subfix2.jsonl'):
        vs = mz(r['b'])[r['c'] - 1]['v']; t = vs[r['v'] - 1]
        if t.count(r['old']) != 1: bad.append(('subfix2', r['b'], r['c'], r['v'], r['old'])); continue
        vs[r['v'] - 1] = t.replace(r['old'], r['new']); changed_verses.append((r['b'], r['c'], r['v'], r['old'], r['new']))
    n4 = 0
    for r in rows(f'{R}/rev4/out2/*.jsonl'):
        vs = mz(r['b'])[r['c'] - 1]['v']; t = vs[r['v'] - 1]
        if t.count(r['old']) != 1: bad.append(('rev4', r['b'], r['c'], r['v'], r['old'])); continue
        vs[r['v'] - 1] = t.replace(r['old'], r['new']); n4 += 1
        changed_verses.append((r['b'], r['c'], r['v'], r['old'], r['new']))
        xc = xx(r['b']).setdefault(str(r['c']), {}); vn = xc.setdefault('vn', {}).setdefault(str(r['v']), [])
        vn[:] = [m for m in vn if not (m.get('fx') and m.get('now') == r['old'])]   # 같은 자리의 옛 풀이는 새 것으로
        vn.append({'he': r['he'], 'rd': r['rd'], 'm': '원어 수정', 'fx': 1, 'krv': r['krv'], 'gl': r['gl'], 'was': r['old'], 'now': r['new'], 't': r['why'], 'alt': [], 'pick': ''})
    for b, d in MZ.items(): json.dump(d, open(f'{OUTB}/mz/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    for b, d in XX.items(): json.dump(d, open(f'{OUTB}/x/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    log['본문 고침'] = f'표기 {len([1 for _ in rows(f"{R}/notes7/subfix2.jsonl")])} · 원어 {n4}'
    if bad: log['본문 고침 못 함(old 가 절에 정확히 한 번 있지 않음)'] = bad
    # 밑줄(ln)·옛 절 풀이가 바뀐 낱말에 걸려 있으면 알림
    warn = []
    for b, c, v, old, new in changed_verses:
        xc = json.load(open(f'{OUTB}/x/{b:02d}.json')).get(str(c), {})
        t = json.load(open(f'{OUTB}/mz/{b:02d}.json'))[c - 1]['v'][v - 1]
        for e in (xc.get('ln') or {}).get(str(v), []):
            if len(e) > 1 and e[1] and e[1] not in t: warn.append(f'{b}:{c}:{v} 밑줄 "{e[1]}" 이 본문에 없음')
        for m in (xc.get('vn') or {}).get(str(v), []):
            if m.get('now') and m['now'] not in t: warn.append(f'{b}:{c}:{v} 절 풀이 now "{m["now"][:20]}" 가 본문에 없음')
    if warn: log['살펴볼 것'] = warn

# 7. forms, para
FM = mod('forms', f'{R}/notes7/forms.py'); FM.run(OUTB)
PA = mod('para', f'{R}/notes7/para.py'); log['문단 나눔'] = PA.run(APP)
for k, v in log.items(): print(k, ':', v)
