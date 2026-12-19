# 12-12 사용자: "해설들 다 문단도 안 나누고 가독성 떨어지게 해놨다. 전면 문단 나누고 가독성 좋게 두서 있게."
# 빌드 때 모든 해설 카드(nt)의 긴 문단과 절 풀이(vn)의 긴 글을 문장 경계에서 나눈다. 원본(notes3/out 등)은 건드리지 않는다.
# 규칙(MASTER 15절과 같음)
#  - 한 문단은 한 가지 생각: 2~3문장, 대략 90~190자. 230자를 넘기면 반드시 나눈다.
#  - 새 생각을 여는 말(그래서·그런데·하지만·또·다만·반면·이처럼·한편·첫째…)로 시작하는 문장 앞에서 먼저 끊는다.
#  - 문장 하나가 길면(인용·괄호 포함) 그대로 둔다. 따옴표 ‘’“”·괄호 () 안에서는 끊지 않는다.
#  - 마지막 문단이 한 문장 70자 미만이면 앞 문단에 붙인다(꼬리 한 줄 방지).
import json, glob, re

OPEN = {'(': ')', '‘': '’', '“': '”', '[': ']', '「': '」', '『': '』'}
CONN = re.compile(r'^(그래서|그런데|하지만|그러나|그러니|또한?|다만|반면|이처럼|이렇게|한편|그리고 이|그렇다면|결국|첫째|둘째|셋째|넷째|마지막으로|정리하면|요컨대|따라서|그래도|오히려|여기서|이 (대비|흐름|읽기|말|장면|되풀이|차이|짝)|같은 (말|동사|낱말|꼴)|원어|칼뱅|매튜 헨리|카일|케임브리지|엘리콧|웨슬리|스펄전|켈러|유대 전통|라시|교부|루터)')
SOFT, HARD, MINTAIL = 150, 230, 70


def sentences(p):
    out, buf, stack, i, n = [], [], [], 0, len(p)
    while i < n:
        ch = p[i]; buf.append(ch)
        if ch in OPEN: stack.append(OPEN[ch])
        elif stack and ch == stack[-1]: stack.pop()
        elif ch in '.?!' and not stack:
            j = i + 1
            while j < n and p[j] in '’”)」』': buf.append(p[j]); j += 1
            # 숫자 사이 점(1.5)·말줄임(…)은 끊지 않음
            if (ch == '.' and i > 0 and p[i - 1].isdigit() and j < n and p[j].isdigit()) or (j < n and p[j] not in ' \n'):
                i = j; continue
            out.append(''.join(buf).strip()); buf = []; i = j; continue
        i += 1
    if ''.join(buf).strip(): out.append(''.join(buf).strip())
    if len(stack) > 2: return [p]   # 따옴표가 깨진 글은 손대지 않음
    return out


def split_para(p):
    if not isinstance(p, str) or len(p) <= HARD: return [p]
    ss = sentences(p)
    if len(ss) < 3: return [p]
    groups, cur = [], []
    for s in ss:
        L = sum(len(x) + 1 for x in cur)
        if cur and (L >= HARD or (L + len(s) > HARD and len(cur) >= 2) or (CONN.match(s) and L >= 90 and len(cur) >= 2) or (L >= SOFT and len(cur) >= 3)):
            groups.append(cur); cur = []
        cur.append(s)
    if cur:
        if groups and len(cur) == 1 and len(cur[0]) < MINTAIL: groups[-1] += cur
        else: groups.append(cur)
    return [' '.join(g) for g in groups]


def fix_list(lst):
    out = []; ch = False
    for p in lst:
        if isinstance(p, str):
            parts = [y for x in p.split('\n\n') if x.strip() for y in split_para(x.strip())]   # 작업자가 빈 줄로 나눈 것도 문단으로
            if len(parts) > 1: ch = True
            out.extend(parts)
        else: out.append(p)
    return out, ch


def run(app):
    n_card = n_p = n_vn = 0
    for f in sorted(glob.glob(f'{app}/bible/nt/*.json')):
        d = json.load(open(f)); changed = False
        for cid, c in d.items():
            hit = False
            for bl in c.get('bl') or []:
                for it in bl.get('it') or []:
                    if isinstance(it.get('p'), list):
                        before = len(it['p']); it['p'], ch = fix_list(it['p'])
                        if ch: hit = True; n_p += len(it['p']) - before
            if isinstance(c.get('s'), str) and len(c['s']) > 320:   # 맨 위 요약은 둘까지만
                ss = split_para(c['s'])
                if len(ss) > 1: c['s'] = ss[0] + '\n\n' + ' '.join(ss[1:]); hit = True
            if hit: n_card += 1; changed = True
        if changed: json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    for f in sorted(glob.glob(f'{app}/bible/x/*.json')):
        X = json.load(open(f)); changed = False
        for c, cx in X.items():
            if not isinstance(cx, dict): continue
            for v, ms in (cx.get('vn') or {}).items():
                for m in ms:
                    t = m.get('t')
                    if isinstance(t, str) and len(t) > HARD and '\n\n' not in t:
                        parts = split_para(t)
                        if len(parts) > 1: m['t'] = '\n\n'.join(parts); n_vn += 1; changed = True
        if changed: json.dump(X, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    return {'나눈 카드': n_card, '늘어난 문단': n_p, '나눈 절 풀이': n_vn}


if __name__ == '__main__':
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else None
    if p and p.endswith('.txt'):
        for x in split_para(open(p).read().strip()): print('¶', x)
    else: print(run(p or '/home/claude/renewal/app'))
