# 기존 카드 내용을 짧게 본다(큰 nt/BB.json 을 통째로 읽지 않기 위해).
# 쓰기: python3 notes7/card.py <카드 id> [<카드 id> …]        → 그 카드의 제목·핵심·본문·깊이 읽기 글
#       python3 notes7/card.py -c <책번호> <장>               → 그 장에 걸린 모든 기존 카드의 [절, id, 낱말, 제목, 핵심 한 줄]
import sys, json, glob, re
A = '/home/claude/renewal/app/bible'; O = '/home/claude/renewal/notes3/out'
if '--pre' in sys.argv:   # 12-19: 문법 괄호 풀이·문단 나눔 전 글(빌드 바탕). cfix 의 old 는 이 글에서 잡는다
    sys.argv.remove('--pre'); A = '/home/claude/renewal/notes7/ff/_pre'; O = '/nonexistent'
def find(cid):
    # 12-19 밤: 지금 배포본(app) 글을 먼저 보여 준다(예전에는 notes3/out 원본을 먼저 보여 줘서 배포본과 달랐음)
    for f in sorted(glob.glob(f'{A}/nt/*.json')):
        d = json.load(open(f))
        if cid in d: return d[cid]
    try:
        o = json.load(open(f'{O}/{cid}.json'))
        if not o.get('link'): return {'t': o.get('title'), 's': o.get('core'), 'bl': [{'s': '본문', 'it': [{'p': o.get('body') or []}]}] + [{'s': d.get('h'), 'it': [{'p': d.get('p') or []}]} for d in o.get('deep') or []]}
    except Exception: pass
    for f in sorted(glob.glob(f'{A}/nt/*.json')):
        d = json.load(open(f))
        if cid in d: return d[cid]
def text(o):
    out = [f"제목: {o.get('t')}", f"핵심: {o.get('s')}"]
    for b in o.get('bl') or []:
        out.append(f"[{b.get('s')}]")
        for it in b.get('it') or []:
            if it.get('h'): out.append(f"· {it['h']}")
            out += [p for p in it.get('p') or [] if isinstance(p, str)]
    return '\n'.join(out)
if sys.argv[1] == '-c':
    b, c = int(sys.argv[2]), sys.argv[3]
    x = json.load(open(f'{A}/x/{b:02d}.json')).get(c) or {}; nt = json.load(open(f'{A}/nt/{b:02d}.json'))
    for v, ls in sorted((x.get('ln') or {}).items(), key=lambda z: int(z[0])):
        for l in ls:
            o = nt.get(l[0]) or find(l[0]) or {}
            print(f"{v}절 | {l[0]} | {l[1]} | {o.get('t', '')} | {str(o.get('s', ''))[:90]}")
else:
    for cid in sys.argv[1:]:
        o = find(cid); print(f'===== {cid}'); print(text(o) if o else '(없음)')
