# 헬라어 → 한글 읽기 (이 성경 카드들이 쓰는 표기: 스플랑크니조마이, 엑수시아, 쉰테룬타이, 크리스토스, 유레테 …)
# 그리고 빌드 안전망: 카드 문단에서 한글 읽기 없이 쓴 헬라어 앞에 읽기를 붙인다(12-19 사용자: "헬라어만 써 놓고 어떻게 한글로 읽는지 표기가 빠져 있어").
import re, unicodedata, json, glob, os

CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
JUNG = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
JONG = ['', 'ㄱ', 'ㄲ', 'ㄳ', 'ㄴ', 'ㄵ', 'ㄶ', 'ㄷ', 'ㄹ', 'ㄺ', 'ㄻ', 'ㄼ', 'ㄽ', 'ㄾ', 'ㄿ', 'ㅀ', 'ㅁ', 'ㅂ', 'ㅄ', 'ㅅ', 'ㅆ', 'ㅇ', 'ㅈ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ']


def syl(c, v, j=''):
    return chr(0xAC00 + (CHO.index(c) * 21 + JUNG.index(v)) * 28 + JONG.index(j))


CONS = {'β': 'ㅂ', 'γ': 'ㄱ', 'δ': 'ㄷ', 'ζ': 'ㅈ', 'θ': 'ㅌ', 'κ': 'ㅋ', 'λ': 'ㄹ', 'μ': 'ㅁ', 'ν': 'ㄴ', 'π': 'ㅍ', 'ρ': 'ㄹ',
        'σ': 'ㅅ', 'ς': 'ㅅ', 'τ': 'ㅌ', 'φ': 'ㅍ', 'χ': 'ㅋ'}
VOW = {'α': 'ㅏ', 'ε': 'ㅔ', 'η': 'ㅔ', 'ι': 'ㅣ', 'ο': 'ㅗ', 'ω': 'ㅗ', 'υ': 'ㅟ'}
DIPH = {'αι': ['ㅏ', 'ㅣ'], 'ει': ['ㅔ', 'ㅣ'], 'οι': ['ㅗ', 'ㅣ'], 'ου': ['ㅜ'], 'αυ': ['ㅏ', 'ㅜ'], 'ευ': ['ㅠ'], 'ηυ': ['ㅔ', 'ㅜ'], 'υι': ['ㅟ']}
CODA = {'ㄴ': 'ㄴ', 'ㅁ': 'ㅁ', 'ㅇ': 'ㅇ'}


def base(ch):
    d = unicodedata.normalize('NFD', ch)
    rough = '\u0314' in d
    return d[0].lower(), rough


def tokens(word):
    # 낱자 → [('C', 자음) | ('V', [모음…])] , 거친 숨표는 ㅎ
    letters = [base(c) for c in word if unicodedata.category(c)[0] == 'L']
    out = []; i = 0; first = True
    while i < len(letters):
        ch, rough = letters[i]
        nxt = letters[i + 1][0] if i + 1 < len(letters) else ''
        rough2 = letters[i + 1][1] if i + 1 < len(letters) else False
        if first and (rough or rough2) and (ch in VOW or ch + nxt in DIPH) and ch + nxt not in ('ευ', 'ου'):
            out.append(('C', 'ㅎ'))
        first = False
        if ch + nxt in DIPH and not (ch == 'υ' and nxt == 'ι' and False):
            # 분음 부호(¨)가 붙은 두 번째 모음은 따로 읽음
            if '\u0308' in unicodedata.normalize('NFD', [c for c in word if unicodedata.category(c)[0] == 'L'][i + 1]):
                out.append(('V', [VOW[ch]])); i += 1; continue
            out.append(('V', DIPH[ch + nxt])); i += 2; continue
        if ch in VOW:
            out.append(('V', [VOW[ch]])); i += 1; continue
        if ch == 'ρ' and rough: out.append(('C', 'ㄹ')); i += 1; continue
        if ch == 'λ': out.append(('L', 'ㄹ')); i += 1; continue
        if ch == 'ρ': out.append(('R', 'ㄹ')); i += 1; continue
        if ch == 'γ' and nxt in ('γ', 'κ', 'χ', 'ξ'): out.append(('C', 'ㅇ')); i += 1; continue
        if ch == 'ξ': out += [('X', 'ㄱ'), ('C', 'ㅅ')]; i += 1; continue
        if ch == 'ψ': out += [('X', 'ㅂ'), ('C', 'ㅅ')]; i += 1; continue
        if ch in CONS:
            # 같은 자음 둘(λλ, ππ, σσ …)은 하나로, 단 λλ·μμ·νν·ρρ 는 받침+첫소리
            if nxt == ch and ch in 'πτκσβδθφχ': i += 1
            out.append(('C', CONS[ch])); i += 1; continue
        i += 1
    return out


def ko(word):
    t = tokens(word); res = []; i = 0   # res: [초, 중, 종, 넣은ㅡ]
    while i < len(t):
        k, x = t[i]
        if k == 'V':
            for v in x: res.append(['ㅇ', v, '', False])
            i += 1; continue
        nk = t[i + 1] if i + 1 < len(t) else None
        if nk and nk[0] == 'V':
            if k == 'L' and res and res[-1][2] == '': res[-1][2] = 'ㄹ'   # 모음 사이·자음 뒤 λ 는 ㄹㄹ (바실레이아, 스플랑크, 에클레시아)
            res.append([x if k != 'X' else ('ㅋ' if x == 'ㄱ' else 'ㅍ'), nk[1][0], '', False])
            for v in nk[1][1:]: res.append(['ㅇ', v, '', False])
            i += 2; continue
        if k == 'L':
            if res and res[-1][2] == '' and not res[-1][3]: res[-1][2] = 'ㄹ'
            elif not (res and res[-1][2] == 'ㄹ'): res.append(['ㄹ', 'ㅡ', '', True])
            i += 1; continue
        if k == 'X':   # ξ ψ 의 앞소리: 앞 음절이 모음으로 끝나면 받침, 아니면 크/프
            if res and res[-1][2] == '' and not res[-1][3]: res[-1][2] = x
            else: res.append(['ㅋ' if x == 'ㄱ' else 'ㅍ', 'ㅡ', '', True])
            i += 1; continue
        if x in CODA and res and res[-1][2] == '' and not res[-1][3]:
            res[-1][2] = CODA[x]; i += 1; continue
        res.append([x, 'ㅡ', '', True]); i += 1
    return ''.join(syl(c, v, j) for c, v, j, _ in res)


def read(phrase):
    ws = re.findall(r'[\u0370-\u03FF\u1F00-\u1FFF]+', phrase)
    return ' '.join(ko(w) for w in ws)


GR = r'[\u0370-\u03FF\u1F00-\u1FFF]'
GRUN = re.compile(GR + r'(?:[\u0370-\u03FF\u1F00-\u1FFF\s’\'ʼ᾽]*' + GR + r')?')


def fix_para(p):
    """괄호 밖 헬라어 → '읽기(헬라어)', 괄호 안에 헬라어만 있으면 '(읽기, 헬라어)'."""
    out = []; last = 0; n = 0
    for m in GRUN.finditer(p):
        s = m.start(); depth = p[:s].count('(') - p[:s].count(')')
        g = m.group(0)
        if depth <= 0:
            out.append(p[last:s]); out.append(f'{read(g)}({g})'); last = m.end(); n += 1
    out.append(p[last:]); p = ''.join(out)

    cnt = [0]

    def par(mm):
        inner = mm.group(1)
        if re.search(r'[가-힣]', inner) or not re.search(GR, inner): return mm.group(0)
        prev = re.search(r'([가-힣]+(?:\s[가-힣]+){0,3})[’\']?$', p[:mm.start()])
        if prev and similar(prev.group(1), read(inner)): return mm.group(0)   # 바로 앞이 이미 한글 읽기
        cnt[0] += 1
        return f'({read(inner)}, {inner})'
    p2 = re.sub(r'\(([^()]*)\)', par, p)
    return p2, n + cnt[0]


def cho(t):
    return ''.join(CHO[(ord(c) - 0xAC00) // 588] for c in t if '가' <= c <= '힣')


def similar(a, b):
    import difflib
    a, b = cho(a.replace(' ', '')), cho(b.replace(' ', ''))
    if not a or not b: return False
    tail = a[-len(b):] if len(a) > len(b) else a
    return difflib.SequenceMatcher(None, tail, b).ratio() >= 0.6


def run(app):
    tot = 0; nc = 0
    for f in sorted(glob.glob(f'{app}/bible/nt/*.json')):
        d = json.load(open(f)); ch = False
        for cid, cd in d.items():
            hit = False
            for s in cd.get('bl') or []:
                for it in s.get('it') or []:
                    ps = it.get('p') or []
                    for i, p in enumerate(ps):
                        if not isinstance(p, str) or not re.search(GR, p): continue
                        q, k = fix_para(p)
                        if k: ps[i] = q; tot += k; hit = True
            if hit: nc += 1; ch = True
        if ch: json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    nv = 0   # 절 풀이(x 의 vn t) 도
    for b in range(40, 67):
        f = f'{app}/bible/x/{b:02d}.json'
        if not os.path.exists(f): continue
        d = json.load(open(f)); ch = False
        for cx in d.values():
            if not isinstance(cx, dict): continue
            for ns in (cx.get('vn') or {}).values():
                for n in ns:
                    t = n.get('t')
                    if isinstance(t, str) and re.search(GR, t):
                        q, k = fix_para(t)
                        if k: n['t'] = q; nv += k; ch = True
        if ch: json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    return {'읽기 붙인 카드': nc, '붙인 곳': tot, '절 풀이': nv}


if __name__ == '__main__':
    for w in ['σπλαγχνίζομαι', 'ἐσπλαγχνίσθη', 'ἐξουσίαν', 'Χριστός', 'συντηροῦνται', 'ἀμφότεροι', 'εὑρέθη', 'κράσπεδον', 'ἔχει', 'ἀφιέναι',
              'ἐπὶ τῆς γῆς', 'ἄγγελος', 'ἄλλος', 'ψυχή', 'ῥάκους', 'ἀγνάφου', 'Ἰησοῦς', 'υἱός', 'ἐσκυλμένοι καὶ ἐρριμμένοι', 'βασιλεία', 'μετανοεῖτε',
              'λόγος', 'ἀγάπη', 'πνεῦμα', 'ἐκκλησία', 'δικαιοσύνη', 'σάρξ', 'ἰδού', 'ὅτι', 'τέλειος', 'μακάριοι', 'θλῖψις', 'ἀδελφός', 'ἐγγίζω']:
        print(w, read(w))
