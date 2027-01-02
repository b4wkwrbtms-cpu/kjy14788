# 원어 문법 이름이 사라졌는지 보는 점검 (2027-01-02, 사용자 “민수기부터 그렇게 해”)
# python3 gramchk.py <시험 빌드 bible 폴더> 책 장 [책 장 …] [--base 견줄 bible 폴더]
# 1) 고침 줄(nt/cfix/ntvBBCCCa·c): old 에 있던 이름이 지금 카드 전체에 없으면 적는다.
# 2) 지금 서가(base)의 카드와 시험 빌드의 같은 카드를 견줘 이름이 줄었으면 적는다(통째로 새로 쓴 카드도 잡힘).
# 3) base 에서 그 장에 걸려 있다가 빠진 카드 가운데 이름이 있던 것도 적는다.
# python3 gramchk.py --vid ntvBBCCCc : 작업자가 낸 파일만 보는 점검(빌드 없이)
# 사라진 곳이 있으면 끝값 1 → 0 이 될 때까지 배포하지 않는다. 일부러 뺀 것(풀이가 틀림)은 nt/gram_ok.json 에 {"카드 id":"까닭"}.
import sys, json, glob, re, os
H = os.path.dirname(os.path.abspath(__file__))
TERMS = ['독립 부정사', '부정사', '분사', '명령형', '피엘', '히필', '니팔', '히트파엘', '지시형', '와익톨', '호팔', '푸알', '미완료']
def terms(s):
    t = {x for x in TERMS if x in s}
    if '완료' in s.replace('미완료', ''): t.add('완료')
    if re.search(r'(?<![가-힣])칼(?= (미완료|완료|와익톨|분사|수동|능동|부정사|독립|연계|명령|지시|바브|어간|꼴))|[,)])', s): t.add('칼')
    return t
def load(O):
    A = {}
    for f in glob.glob(f'{O}/nt/*.json'): A.update(json.load(open(f)))
    return {k: json.dumps(v, ensure_ascii=False) for k, v in A.items()}
def links(O, b, c):
    f = f'{O}/x/{b:02d}.json'
    x = json.load(open(f)).get(str(c), {}) if os.path.exists(f) else {}
    return {l[0] for L in x.get('ln', {}).values() for l in L}
def run(a):
    base = '/home/claude/kjy14788/bible'
    if '--base' in a: i = a.index('--base'); base = a[i + 1]; a = a[:i] + a[i + 2:]
    O = a[0]; N = load(O); B = load(base)
    ok = json.load(open(f'{H}/nt/gram_ok.json')) if os.path.exists(f'{H}/nt/gram_ok.json') else {}
    bad = 0
    for b, c in zip(map(int, a[1::2]), map(int, a[2::2])):
        out = []; seen = set()
        for x in 'ac':
            f = f'{H}/nt/cfix/ntv{b:02d}{c:03d}{x}.jsonl'
            for l in (open(f) if os.path.exists(f) else []):
                if not l.strip(): continue
                r = json.loads(l); i = r.get('id')
                m = terms(r.get('old') or '') - terms(r.get('new') or '') - terms(N.get(i, ''))
                if m and i not in ok: out.append((i, m, r['old'], r.get('new') or '(뺌)')); seen.add(i)
        old, new = links(base, b, c), links(O, b, c)
        for i in sorted(old):
            if i in seen or i in ok or i not in B: continue
            m = terms(B[i]) - terms(N.get(i, ''))
            if m: out.append((i, m, '(카드 전체 견줌)', '없는 카드' if i not in N else '(카드 전체 견줌)'))
            elif i not in new and terms(B[i]) and re.match(rf'(ot|sw)-{b:02d}-0*{c}-', i): out.append((i, terms(B[i]), '(이 장 카드)', '이 장에서 연결이 빠짐'))
        print(f'== {b}:{c} 사라진 곳 {len(out)}')
        for i, m, o, n in out: print(' ', i, ', '.join(sorted(m)), '\n     앞:', o[:260], '\n     뒤:', n[:260])
        bad += len(out)
    return bad
def vid(V):   # 작업자가 스스로 보는 점검: 줄의 old 에 있던 이름이 그 줄 new(또는 같은 카드의 다른 new)에 있는가
    R = [json.loads(l) for l in open(f'{H}/nt/cfix/{V}.jsonl') if l.strip()]; n = 0
    for r in R:
        m = terms(r.get('old') or '') - set().union(*[terms(q.get('new') or '') for q in R if q.get('id') == r.get('id')])
        if m: n += 1; print(r.get('id'), ', '.join(sorted(m)), '\n     앞:', r['old'][:260], '\n     뒤:', (r.get('new') or '(뺌)')[:260])
    print(f'{V} 이름이 사라진 줄 {n}'); return n
if __name__ == '__main__' and '--vid' in sys.argv: sys.exit(1 if vid(sys.argv[-1]) else 0)
if __name__ == '__main__': sys.exit(1 if run(sys.argv[1:]) else 0)
