# 카리스 종합주석(비공개 복원본)에서 한 절을 다루는 쪽 찾기. 창세기(구약 01~06권)부터.
# 쓰기: python3 notes7/charis.py 1 6 11      → [쪽 파일, 쪽 종류, 그 절 머리(★)인지, 언급 수]
# 카리스는 참고 자료다(12-08 사용자: 맹신 금지). 문장을 옮기지 않는다. 사실 자료는 원어로 다시 확인한다.
import os, re, sys, glob
C = '/home/claude/private/charis'
VOL = {1: [(1, 6, 'v01'), (7, 15, 'v02'), (16, 23, 'v03'), (24, 30, 'v04'), (31, 38, 'v05'), (39, 50, 'v06')]}
KIND = re.compile(r'^\s*(원어\s?강해|본문\s?강해|인물\s?강해|구속사\s?강해|단원 구속사|교리\s?강해|설교|주석|예화|창세기 서론)\s*[ㆍ·]')
_pages = {}
def pages(vol):
    if vol in _pages: return _pages[vol]
    fs = sorted(glob.glob(f'{C}/{vol}/*/p*.txt')); out = []; kind = ''
    for f in fs:
        t = open(f).read(); k = KIND.match(t.split('\n', 1)[0]) or KIND.match('\n'.join(t.split('\n')[:3]))
        m = KIND.search('\n'.join(t.split('\n')[:3]))
        if m: kind = re.sub(r'\s', '', m.group(1))
        out.append((f, kind, t))
    _pages[vol] = out; return out
def find(b, c, v):
    vol = next((x[2] for x in VOL.get(b, []) if x[0] <= c <= x[1]), None)
    if not vol: return []
    pat = re.compile(rf'(?<![\d:]){c}\s?:\s?{v}(?![\d])'); head = re.compile(rf'\({c}\s?:\s?{v}\)\s*$|^\s*{c}:{v}\s', re.M)
    res = []
    for f, kind, t in pages(vol):
        n = len(pat.findall(t))
        if n: res.append((f, kind or '?', bool(head.search(t)), n))
    res.sort(key=lambda r: (not r[2], r[1] != '원어강해', -r[3]))
    return res
if __name__ == '__main__':
    b, c, v = map(int, sys.argv[1:4])
    for f, k, h, n in find(b, c, v)[:12]:
        print(f, k, '★' if h else '', n)
