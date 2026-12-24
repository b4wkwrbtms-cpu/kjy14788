# 독자가 읽는 문단 검사(보강·장부 공용). check(p, where, defb) → 오류 목록. 판단이 아니라 기계가 잡는 것만.
import re, json, sys, os
R = '/home/claude/renewal'
sys.path.insert(0, f'{R}/notes7')
import grko, anon
JARGON = re.compile(r'직접 셈|꾸러미|점검표|작업자|총괄|장부|대목 \d|formfix|[a-z_]+\.py\b|우리 자료|이번 자료|요약 도구|target|SBLGNT|MorphGNT|STEPBible|Bible ?Hub|위키(?!백과에 정리된 내용이고)|블로그|사이트|(?<!책 본문은 )확인하지 못했|확인 못 했|이번에 (읽|확인)|읽은 (요약|주석|페이지|자료)|이 카드가 (읽|확인)|이 카드는|제 추론|제 관찰|private|pages/|\.txt|\.pdf|\.png|쪽 그림')
VAGUE = re.compile(r'분포|자리가 뜻|자리 자체가 (말|뜻)|쓰인 자리가 (말|뜻|보여)|놓인 자리가 뜻')
HAPSHO = re.compile(r'(습니다|입니다|합니다|십시오|습니까|ㅂ니까)[.?!\"”]')
FORM = re.compile(r'(?<![가-힣])(미완료|아오리스트|부정과거|과거완료|현재완료|중간태|수동태|가정법|희구법|명령법|직설법|현재 분사|분사|부정사)')
GEN2 = re.compile(r'모두|언제나|항상|같은 꼴|유일|오직|한 번도|번 모두|에만 나와|에만 쓰|만 쓰여|만 쓰였|써 왔|결코|처음으로|똑같은 말')
BN = json.load(open(f'{R}/book_names.json'))
AB = {'마': 40, '막': 41, '눅': 42, '요': 43, '행': 44, '롬': 45, '고전': 46, '고후': 47, '갈': 48, '엡': 49, '빌': 50, '골': 51, '히': 58, '약': 59, '벧전': 60, '계': 66,
      '창': 1, '출': 2, '레': 3, '민': 4, '신': 5, '수': 6, '삿': 7, '삼상': 9, '삼하': 10, '왕상': 11, '왕하': 12, '시': 19, '잠': 20, '사': 23, '렘': 24, '겔': 26, '단': 27, '호': 28, '욜': 29, '암': 30, '미': 33, '슥': 38, '말': 39}
AB.update({n: i + 1 for i, n in enumerate(BN)})
_MZ = {}

def verse(b, c, v, build=None):
    base = build or f'{R}/app/bible'
    if (base, b) not in _MZ:
        try: _MZ[(base, b)] = json.load(open(f'{base}/mz/{b:02d}.json'))
        except Exception: _MZ[(base, b)] = None
    try: return _MZ[(base, b)][c - 1]['v'][v - 1]
    except Exception: return None

_N = lambda s: re.sub(r'[\s\.,!?“”‘’\'"·…—–\-:;]', '', re.sub(r'\([^()]*\)', '', s))
QREF = re.compile(r'‘([^’]{2,60})’\s*\(([^()]{3,60})\)')
REF = re.compile(r'(?:([가-힣]+)\s*)?(\d+):(\d+)(?:[–-](\d+))?')

def quotes(p, defb, build=None):
    """‘인용’(책 장:절) 꼴은 지금 본문 글자 그대로여야 한다."""
    bad = []
    for m in QREF.finditer(p):
        ph, refs = m.group(1), m.group(2)
        if re.search(r'[Ͱ-Ͽἀ-῿א-ת]', refs + ph): continue
        b = defb; rs = []
        for r in re.split(r'[;,]', refs):
            mm = REF.search(r)
            if not mm: continue
            if mm.group(1):
                if mm.group(1) in AB: b = AB[mm.group(1)]
                else: continue
            rs.append((b, int(mm.group(2)), int(mm.group(3)), int(mm.group(4) or mm.group(3))))
        for b_, c, v1, v2 in rs:
            txt = ''.join(verse(b_, c, v, build) or '' for v in range(v1, v2 + 1))
            if txt and _N(ph) not in _N(txt): bad.append(f'‘{ph}’({refs}) — 지금 본문 {BN[b_-1]} {c}:{v1} 글자와 다름')
    return bad

def check(p, where, defb=41, build=None):
    err = []; p = (p or '').strip()
    if not p: return [f'빈 문단 {where}']
    if grko.fix_para(p)[1]: err.append(f'헬라어에 한글 읽기 없음 {where} — 읽기(헬라어) 꼴로 [{p[:24]}…]')
    for q in [s for s in p.split('\n\n') if s.strip()]:
        if len(q) > 230: err.append(f'230자 넘는 문단 {where} ({len(q)}자) [{q[:20]}…]')
        if HAPSHO.search(re.sub(r'[“‘][^”’]*[”’]', '', q)): err.append(f'합쇼체 {where} [{q[:20]}…]')
        m = JARGON.search(q)
        if m: err.append(f'작업 말 {where} [{m.group(0)}]')
        m = VAGUE.search(q)
        if m: err.append(f'뭉뚱그린 말 {where} [{m.group(0)}]')
        if FORM.search(q) and not re.search(r'꼴|뜻|그려|보는|그래서|라는|말해|나타내', q): err.append(f'형태 이름만 있는 문단 {where} [{q[:24]}…]')
        for a in anon.find(q): err.append(f'누구인지 없는 남의 말 {where}: {a[:50]}')
        for s in re.split(r'(?<=[.?!])\s+', q):
            if GEN2.search(s) and not re.search(r'\d+:\d+|\d+번|\d+회|\d+곳', s): err.append(f'일반화 문장에 장:절·횟수 근거 없음 {where} [{s[:40]}…]')
        for m in re.finditer(r'[“"]([^”"]{16,})[”"]', q):
            if re.search(r'사전|IVP|켈러|로이드존스', q): err.append(f'사전·설교 따옴표 15자 넘음 {where} [{m.group(1)[:20]}…]')
        err += [f'{x} {where}' for x in quotes(q, defb, build)]
    return err
