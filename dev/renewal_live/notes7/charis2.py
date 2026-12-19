# 카리스 창세기 정리본(보수판, 장별 md)에서 한 절을 다루는 문단 뽑기. 비공개 자료 — 문장을 옮기지 않고, 사실은 원어로 재확인, 해석은 다른 근거로 확인될 때만(12-08 사용자: 맹신 금지).
# 쓰기: python3 notes7/charis2.py 1 6 11 [최대 글자 수=5000]
import re, sys, os
D = {1: '/home/claude/private/charis/final/01_창세기'}
def get(b, c, v, lim=5000):
    p = f'{D.get(b, "")}/{c:03d}.md'
    if not os.path.exists(p): return ''
    t = open(p).read(); out = []; sec = ''
    pat = re.compile(rf'(?<![\d:]){c}\s?:\s?{v}(?!\d)|\({v}절\)|\b{v}절\b')
    paras = re.split(r'\n\s*\n', t)
    for pa in paras:
        m = re.match(r'##\s*(.+)', pa.strip())
        if m: sec = m.group(1).strip()
        if sec in ('원어 강해', '주석', '원문 분해 및 직역', '본문 강해') and pat.search(pa):
            out.append(f'[{sec}] ' + pa.strip())
    order = {'원어 강해': 0, '원문 분해 및 직역': 1, '주석': 2, '본문 강해': 3}
    out.sort(key=lambda s: order.get(s[1:s.index(']')], 9))
    s = '\n\n'.join(out)
    return s[:lim] + ('\n…(줄임)' if len(s) > lim else '')
if __name__ == '__main__':
    a = list(map(int, sys.argv[1:4])); lim = int(sys.argv[4]) if len(sys.argv) > 4 else 5000
    print(get(*a, lim=lim))
