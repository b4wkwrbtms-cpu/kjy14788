# IVP 성경신학사전에서 한 장의 절을 언급한 대목을 전부 잘라 낸다(비공개 자료, 꾸러미에만 넣음).
# 쓰기: python3 notes7/ivpx.py 41 2  → 대목 목록(JSON)을 표준 출력. ivp_excerpts(b,c) 로도 쓴다.
import re, glob, json, os, sys
AB = "창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계".split()
NUM = {a: i + 1 for i, a in enumerate(AB)}
for o, r in {'녹': '눅', '엠': '엡', '용': '욥'}.items(): NUM[o] = NUM[r]
ALT = sorted(NUM, key=len, reverse=True)
BK = re.compile(r'(?<![가-힣])(' + '|'.join(ALT) + r')\s*(\d{1,3})\s*[:：]\s*(\d{1,3})(?:\s*[-–~]\s*(\d{1,3}))?')
CONT = re.compile(r'^\s*[,;]\s*(?:(\d{1,3})\s*[:：]\s*)?(\d{1,3})(?:\s*[-–~]\s*(\d{1,3}))?')
BASE = '/home/claude/private/ivp'
HEADS = json.load(open(f'{BASE}/page_heads.json'))
W = 520   # 언급 앞뒤로 자르는 글자 수

def refs_in(t, b, c):
    """글 t 에서 책 b 장 c 의 절 언급 위치를 [(시작, 끝, v1, v2)] 로."""
    out = []
    for m in BK.finditer(t):
        bb, cc, v1 = NUM[m.group(1)], int(m.group(2)), int(m.group(3))
        v2 = int(m.group(4)) if m.group(4) and int(m.group(4)) >= v1 else v1
        if bb == b and cc == c: out.append((m.start(), m.end(), v1, v2))
        pos, rest = m.end(), t[m.end():m.end() + 160]
        while True:
            n = CONT.match(rest)
            if not n: break
            if n.group(1): cc = int(n.group(1))
            w1 = int(n.group(2)); w2 = int(n.group(3)) if n.group(3) and int(n.group(3)) >= w1 else w1
            if bb == b and cc == c: out.append((pos + n.start(), pos + n.end(), w1, w2))
            pos += n.end(); rest = rest[n.end():]
    return out

def ivp_excerpts(b, c):
    ex = []
    for f in sorted(glob.glob(f'{BASE}/pages/*.txt')):
        p = int(os.path.basename(f)[:4])
        t = re.sub(r'\s+', ' ', open(f, encoding='utf-8', errors='ignore').read())
        rs = refs_in(t, b, c)
        if not rs: continue
        # 가까운 언급은 한 대목으로 묶는다
        rs.sort(); groups = []
        for s, e, v1, v2 in rs:
            if groups and s - groups[-1]['e'] < W: groups[-1]['e'] = e; groups[-1]['vs'].append((v1, v2))
            else: groups.append({'s': s, 'e': e, 'vs': [(v1, v2)]})
        for i, g in enumerate(groups):
            a, z = max(0, g['s'] - W), min(len(t), g['e'] + W)
            vs = sorted(set(g['vs']))
            ex.append({'key': f'{p}-{i+1}', '쪽': p, '쪽 머리(스캔, 깨졌을 수 있음)': HEADS.get(str(p), ''),
                       '절': [f'{c}:{v1}' if v1 == v2 else f'{c}:{v1}–{v2}' for v1, v2 in vs],
                       '대목': ('…' if a else '') + t[a:z] + ('…' if z < len(t) else ''),
                       '쪽 전체': f'{BASE}/pages/{p:04d}.txt'})
    return ex

if __name__ == '__main__':
    b, c = int(sys.argv[1]), int(sys.argv[2])
    ex = ivp_excerpts(b, c)
    if '--stat' in sys.argv:
        print(len(ex), '대목', len(set(e['쪽'] for e in ex)), '쪽', sum(len(e['대목']) for e in ex), '자')
    else: print(json.dumps(ex, ensure_ascii=False, indent=1))
