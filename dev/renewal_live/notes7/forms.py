# 원어 형태 표시 (12-08 사용자: "어떤 단어에 근거해서 수동태이기에 이와 같은 해석을 했다고 자세히 밝혀야 해")
# 절 풀이(vn)의 '개역한글과 달라진 곳'(fx)·'원어로 읽으면 가능한 해석'(ix) 항목마다
# 그 원어 낱말의 형태(어간·시제·태·인칭…)를 OSHB(구약)·MorphGNT(신약) 형태 분석으로 붙인다 → 항목의 'fm'.
# 쓰기: python3 notes7/forms.py            → app/bible/x/*.json 에 fm 을 넣는다(mkapp.py 끝에서도 부른다)
#       python3 notes7/forms.py 1 6 11     → 그 절 낱말들의 형태를 보여 준다
import json, os, re, sys, glob, unicodedata
R = '/home/claude/renewal'; O = '/home/claude/bw/orig'
VMAP = '/home/claude/data_src/morphhb/wlc/VerseMap.xml'
OSIS = ['Gen', 'Exod', 'Lev', 'Num', 'Deut', 'Josh', 'Judg', 'Ruth', '1Sam', '2Sam', '1Kgs', '2Kgs', '1Chr', '2Chr', 'Ezra', 'Neh', 'Esth', 'Job', 'Ps', 'Prov', 'Eccl', 'Song', 'Isa', 'Jer', 'Lam', 'Ezek', 'Dan', 'Hos', 'Joel', 'Amos', 'Obad', 'Jonah', 'Mic', 'Nah', 'Hab', 'Zeph', 'Hag', 'Zech', 'Mal']

# ---- 히브리어(OSHB) ----
STEM_H = {'q': ('칼', '기본 능동'), 'N': ('니팔', '흔히 수동·재귀'), 'p': ('피엘', '능동, 흔히 결과·상태로 만듦·반복'), 'P': ('푸알', '피엘의 수동'),
          'h': ('히필', '흔히 사역 능동'), 'H': ('호팔', '히필의 수동'), 't': ('히트파엘', '흔히 재귀·상호'),
          'o': ('폴렐', '능동, 피엘과 비슷'), 'O': ('폴랄', '폴렐의 수동'), 'r': ('히트폴렐', '재귀'), 'm': ('포엘', '능동'), 'M': ('포알', '수동'),
          'k': ('팔렐', '능동'), 'K': ('풀랄', '수동'), 'Q': ('칼 수동', '기본형의 수동'), 'l': ('필펠', '능동, 되풀이'), 'L': ('폴팔', '필펠의 수동'),
          'f': ('히트팔펠', '재귀'), 'D': ('니트파엘', '재귀·수동'), 'j': ('페알랄', '능동'), 'i': ('필렐', '능동'), 'u': ('호트파알', '재귀 수동'),
          'c': ('티필', '사역'), 'v': ('히쉬타펠', '엎드려 절하다 꼴'), 'w': ('니트팔렐', '재귀'), 'y': ('니트포엘', '재귀'), 'z': ('히트포엘', '재귀')}
STEM_A = {'q': ('프알', '기본 능동'), 'Q': ('프일', '기본형의 수동'), 'u': ('히트프엘', '재귀·수동'), 'p': ('파엘', '능동, 흔히 강조'),
          'P': ('이트파알', '파엘의 재귀·수동'), 'M': ('히트파알', '파엘의 재귀·수동'), 'a': ('아펠', '사역 능동'), 'h': ('하펠', '사역 능동'),
          's': ('사펠', '사역'), 'e': ('샤펠', '사역'), 'H': ('호팔', '사역의 수동'), 'i': ('이트프엘', '재귀·수동'), 't': ('히쉬타펠', '재귀'),
          'v': ('이쉬타펠', '재귀'), 'w': ('히트아펠', '재귀'), 'o': ('폴렐', '능동'), 'z': ('이트포엘', '재귀'), 'r': ('히트폴렐', '재귀'),
          'f': ('히트팔펠', '재귀'), 'b': ('헤팔', '사역'), 'c': ('티펠', '사역'), 'm': ('포엘', '능동'), 'l': ('팔펠', '능동'), 'L': ('이트팔펠', '재귀'),
          'O': ('이트폴렐', '재귀'), 'G': ('이타팔', '사역의 수동')}
CONJ = {'p': ('완료', '끝난 일로 봄'), 'q': ('바브 완료', '흔히 앞 일에 이어지는 일'), 'i': ('미완료', '끝나지 않은 일: 미래·반복·진행 등'),
        'w': ('와익톨', '이야기 속 과거'), 'h': ('청유형', '~하자'), 'j': ('지시형', '~하게 하라'), 'v': ('명령형', ''),
        'r': ('능동 분사', ''), 's': ('수동 분사', ''), 'a': ('독립 부정사', ''), 'c': ('연계 부정사', '')}
PER = {'1': '1인칭', '2': '2인칭', '3': '3인칭'}
GEN = {'m': '남성', 'f': '여성', 'b': '공성', 'c': '공성'}
NUM = {'s': '단수', 'p': '복수', 'd': '쌍수'}
STATE = {'c': '연계형', 'd': '한정'}
SUF = '접미 대명사'

def he_label(morph):
    """'HC/VNw3fs' → '니팔(흔히 수동·재귀) · 와익톨(이야기 속 과거) · 3인칭 여성 단수'. 동사·분사·부정사만, 아니면 명사 수 정도."""
    if not morph: return ''
    lang = morph[0]; segs = morph[1:].split('/')
    for sg in segs:
        if sg.startswith('V') and len(sg) >= 3:
            st = (STEM_A if lang == 'A' else STEM_H).get(sg[1]); cj = CONJ.get(sg[2])
            if not st or not cj: return ''
            if sg[2] == 's': out = [st[0], '수동 분사']            # 칼 수동 분사 등: '기본 능동'과 '수동'이 엇갈려 보이지 않게
            elif sg[2] == 'r': out = [f'{st[0]}({st[1]})', '능동 분사' if sg[1] == 'q' else '분사']
            else: out = [f'{st[0]}({st[1]})', f'{cj[0]}({cj[1]})' if cj[1] else cj[0]]
            rest = sg[3:]; pgn = []
            if sg[2] in 'rs':   # 분사: 성·수·상태
                if len(rest) >= 1: pgn.append(GEN.get(rest[0], ''))
                if len(rest) >= 2: pgn.append(NUM.get(rest[1], ''))
                if len(rest) >= 3 and rest[2] in STATE: pgn.append(STATE[rest[2]])
            elif sg[2] in 'ac':
                pass
            else:
                if len(rest) >= 1: pgn.append(PER.get(rest[0], ''))
                if len(rest) >= 2: pgn.append(GEN.get(rest[1], ''))
                if len(rest) >= 3: pgn.append(NUM.get(rest[2], ''))
            pgn = ' '.join(x for x in pgn if x)
            if pgn: out.append(pgn)
            if (lang == 'A'): out.insert(0, '아람어')
            return ' · '.join(out)
    return ''

# ---- 헬라어(MorphGNT: 'V- 3API-S--') ----
TENSE = {'P': '현재', 'I': '미완료', 'F': '미래', 'A': '아오리스트', 'X': '현재완료', 'Y': '과거완료'}
VOICE = {'A': '능동태', 'M': '중간태', 'P': '수동태'}
MOOD = {'I': '직설법', 'D': '명령법', 'S': '가정법', 'O': '희구법', 'N': '부정사', 'P': '분사'}
CASE = {'N': '주격', 'G': '속격', 'D': '여격', 'A': '대격', 'V': '호격'}
NUMG = {'S': '단수', 'P': '복수'}
GENG = {'M': '남성', 'F': '여성', 'N': '중성'}
def gr_label(morph, lemma):
    if not morph or not morph.startswith('V'): return ''
    p = morph.split(' ', 1)[1] if ' ' in morph else ''
    if len(p) < 8: return ''
    per, ten, voi, moo, cas, num, gen = p[0], p[1], p[2], p[3], p[4], p[5], p[6]
    out = [TENSE.get(ten, ''), VOICE.get(voi, ''), MOOD.get(moo, '')]
    if voi in 'MP' and re.search(r'(ομαι|μαι)$', lemma or ''):
        out[1] += '(형태만 중간·수동, 뜻은 능동인 이태동사)'
    tail = []
    if moo == 'P': tail = [CASE.get(cas, ''), GENG.get(gen, ''), NUMG.get(num, '')]
    elif moo != 'N': tail = [PER.get(per, ''), NUMG.get(num, '')]
    out = [x for x in out if x]; t = ' '.join(x for x in tail if x)
    if t: out.append(t)
    return ' · '.join(out)

# ---- 절 번호: 한글(=KJV) → WLC ----
def _vmap():
    m = {}
    if not os.path.exists(VMAP): return m
    for bk, wc, wv, kc, kv in re.findall(r'wlc="(\w+)\.(\d+)\.(\d+)" kjv="\w+\.(\d+)\.(\d+)"', open(VMAP).read()):
        m.setdefault(bk, {})[(int(kc), int(kv))] = (int(wc), int(wv))
    return m
VM = _vmap()
_cache = {}
def words(b, c, v):
    if b <= 39:
        c2, v2 = VM.get(OSIS[b - 1], {}).get((c, v), (c, v))
    else: c2, v2 = c, v
    k = (b, c2)
    if k not in _cache:
        p = f'{O}/{b:02d}/{c2:03d}.json'; _cache[k] = json.load(open(p)) if os.path.exists(p) else {}
    return _cache[k].get(str(v2), [])

def strip(s):
    s = unicodedata.normalize('NFD', s or '')
    s = ''.join(ch for ch in s if not ('֑' <= ch <= '֯') and ch not in '/־׀׃ ')   # 강세 부호·마켑·구분 기호
    return unicodedata.normalize('NFC', s)
def cons(s):   # 자음 뼈대(모음 부호 뺌)
    s = unicodedata.normalize('NFD', s or '')
    return ''.join(ch for ch in s if ('א' <= ch <= 'ת') or ch.isalpha() and ord(ch) < 0x0590 or 'Ͱ' <= ch <= 'Ͽ' or 'ἀ' <= ch <= '῿').lower()
def gcons(s):
    s = unicodedata.normalize('NFD', s or '').lower()
    return ''.join(ch for ch in s if 'α' <= ch <= 'ω')

# 12-19 사용자: 형태 이름은 반드시 뜻과 함께 — 화면의 '원어 형태' 줄(fm)에 헬라어 시제·태·법 풀이를 붙인다
GR_GLOSS = {'현재': '현재(지금 이어지거나 되풀이되는 일로 봄)', '미완료': '미완료(지난 일을 이어지던 장면으로 봄)',
            '미래': '미래(앞으로 일어날 일)', '아오리스트': '아오리스트(일을 하나의 사건으로 통째로 봄)',
            '현재완료': '현재완료(이미 일어난 일의 결과가 지금까지 이어짐)', '과거완료': '과거완료(지난 어느 때에 이미 끝나 있던 일)',
            '능동태': '능동태(주어가 직접 함)', '수동태': '수동태(주어가 일을 당함)', '중간태': '중간태(주어가 자기에게·자기를 위해 함)',
            '직설법': '직설법(사실로 말함)', '명령법': '명령법(하라고 시킴)', '가정법': '가정법(가능성·목적·조건)',
            '희구법': '희구법(바람)', '부정사': '부정사(동사를 이름씨처럼 씀)', '분사': '분사(동사를 꾸미는 말처럼 씀)'}
def gr_gloss(lab):
    return ' · '.join(GR_GLOSS.get(p, p) for p in lab.split(' · ')) if lab else lab

# 원어 파일의 형태 표시가 틀린 자리(손으로 확인): (책, 장, 절, 자음) → 표시. 레 2:9 는 앞의 바브 완료(베헤림)에 이어지는 바브 완료(12-29)
FIXM = {(3, 2, 9, 'והקטיר'): 'HC/Vhq3ms'}
def label_for(b, c, v, he, rd=''):
    ws = words(b, c, v)
    if not ws or not he: return ''
    toks = [t for t in re.split(r'[\s־]+', he) if t]
    rds = (rd or '').split()
    nm = dict(zip(toks, rds)) if len(rds) == len(toks) else {}   # 여러 낱말이면 어느 낱말의 꼴인지 한글 읽기로 밝힌다(12-29)
    labs = []
    for t in toks:
        hit = None
        for w in ws:
            if b <= 39:
                if strip(w[0]) == strip(t): hit = w; break
            else:
                if gcons(w[0]) == gcons(t): hit = w; break
        pre = lambda w, f: f(w[0]).endswith(f(t)) and set(cons(w[0])[:len(cons(w[0])) - len(cons(t))]) <= set('ובלכהמש')   # 2027-01-02: 앞에 남는 글자가 접속사·전치사일 때만(‘레아흐’에 ‘아리아흐’의 꼴이 붙던 오류)
        if hit is None and b <= 39 and len(cons(t)) >= 3:   # 앞에 붙은 접속사·전치사(ו, ב, ל, ה…)를 뺀 꼴로 적은 경우: 모음까지 같은 것 먼저
            for w in ws:
                if pre(w, strip): hit = w; break
        if hit is None and b <= 39:
            for w in ws:
                if cons(w[0]) == cons(t): hit = w; break
        if hit is None and b <= 39 and len(cons(t)) >= 3:
            for w in ws:
                if pre(w, cons): hit = w; break
        if hit is None: continue
        lab = he_label(FIXM.get((b, c, v, cons(t)), hit[2])) if b <= 39 else gr_gloss(gr_label(hit[2], hit[1]))
        if lab: labs.append((t, lab))
    if not labs: return ''
    if len(labs) == 1:
        t, l = labs[0]
        return f'{nm[t]}: {l}' if len(toks) > 1 and t in nm else l
    return ' / '.join(f'{nm.get(t, t)}: {l}' for t, l in labs[:3])

def run(root=f'{R}/app/bible'):
    n = tot = 0
    for p in sorted(glob.glob(f'{root}/x/*.json')):
        b = int(os.path.basename(p)[:2]); X = json.load(open(p)); ch = False
        for c, xc in X.items():
            for v, ms in (xc.get('vn') or {}).items():
                for m in ms:
                    if not (m.get('fx') or m.get('ix')) or not m.get('he'): continue
                    tot += 1
                    fm = label_for(b, int(c), int(v), m['he'], m.get('rd'))
                    if fm:
                        if m.get('fm') != fm: m['fm'] = fm; ch = True
                        n += 1
                    elif 'fm' in m: del m['fm']; ch = True
        if ch: json.dump(X, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
    return n, tot

if __name__ == '__main__':
    if len(sys.argv) == 4:
        b, c, v = map(int, sys.argv[1:])
        for w in words(b, c, v):
            print(w[0], w[2], '→', he_label(w[2]) if b <= 39 else gr_label(w[2], w[1]))
    else:
        print('형태 표시', run())
