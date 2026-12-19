# 12-12 사용자: "원어를 설명하면 그 원어가 무슨 의미인지를 설명해줘야지 / 이건 칼 미완료예요 — 이딴식으로만 써넣으면 내가 어떻게 알아먹냐고"
# 빌드 안전망: 해설 카드에서 문법 이름(칼·니팔·피엘·히필…, 완료·미완료·부정사·분사…, 아오리스트·중간태…)이
# 처음 나올 때 바로 뒤 괄호에 쉬운 말 풀이를 붙인다. 카드마다 같은 이름은 한 번만.
# 이미 괄호 풀이가 붙어 있으면(바로 뒤가 '(') 건드리지 않는다. 문맥 속 뜻("그래서 여기서는 ~")은 작업자가 쓴다(MASTER 16절).
import json, glob, re, sys

STEM = {'칼': '동사의 기본꼴', '니팔': "흔히 '~되다, ~받다'나 '스스로 ~하다'", '피엘': "뜻을 세게 하거나 '~하게 만들다'·되풀이",
        '푸알': "피엘의 수동, '~하게 되다'", '히필': "'~하게 하다', 남을 시키는 꼴", '호팔': "히필의 수동, '~하게 됨을 당하다'",
        '히트파엘': "'스스로 ~하다', 서로·되풀이", '힛파엘': "'스스로 ~하다', 서로·되풀이"}
CONJ = {'완료': '이미 일어난 일, 확정된 일로 봄', '미완료': '아직 끝나지 않은 일로 봄, 곧 앞으로 할 일·되풀이하는 일·바람',
        '바브 연속 미완료': "이야기에서 '그러고는 ~했다'로 사건을 이어 감", '와우 연속 미완료': "이야기에서 '그러고는 ~했다'로 사건을 이어 감",
        '바브 완료': "앞 일에 이어 '그러면 ~할 것이다'", '부정사': "'~하기, ~하는 것'", '분사': "'~하는' 모습, 지금 이어지는 상태",
        '명령형': '시키는 말', '지시형': "'~하게 하라, ~하기를'", '청유형': "'~하자, ~하게 해 주세요'",
        '수동 분사': "'~된, ~받은' 상태"}
# 12-20: 신약(헬라어) 카드에는 히브리어 동사 풀이가 아니라 헬라어 풀이를 붙인다(마가 1·5·6장 작업자가 짚음)
GCONJ = {'미완료': "지난 일을 이어지는 장면으로 그림, '~하고 있었다·~하곤 했다'", '완료': '이미 일어난 일의 결과가 지금까지 이어짐',
         '분사': "'~하는' 모습", '수동 분사': "'~받는·~된' 모습", '부정사': "'~하기, ~하는 것'", '명령형': '시키는 말',
         '현재 분사': "'~하고 있는' 모습, 그때 함께 이어지는 일", '현재 수동 분사': "'~받고 있는, ~되고 있는' 모습", '완료 수동 분사': "'이미 ~된' 상태가 이어짐", '완료 분사': "'이미 ~한' 상태가 이어짐"}
PERS = {'1인칭': "주어는 '나'", '2인칭': "주어는 '너'", '3인칭': "주어는 '그'"}
GREEK = {'아오리스트': '일을 한 번의 사건으로 통째로 봄, 흔히 과거', '부정과거': '일을 한 번의 사건으로 통째로 봄, 흔히 과거', '중간태': '주어가 자기에게, 자기를 위해 하는 꼴',
         '가정법': '가능성·바람·목적을 말하는 꼴', '현재완료': '이미 일어나 지금까지 그 결과가 이어짐', '수동태': "'~되다, ~받다'"}

S = '|'.join(sorted(STEM, key=len, reverse=True)); C = '|'.join(sorted(CONJ, key=len, reverse=True))
TERM = re.compile(
    rf'(?<![가-힣])(?P<stem>{S})(?P<pas> 수동)?(?: (?P<conj>{C})형?)?(?: (?P<per>[123]인칭))?(?: (?:남성|여성|공성))?(?: (?P<num>단수|복수))?'
    rf'|(?<![가-힣])(?P<conj2>(?:바브 연속 |와우 연속 )?미완료|완료|부정사|수동 분사|분사|명령형|지시형|청유형)형?'
    rf'|(?<![가-힣])(?P<gk>아오리스트|부정과거|중간태|가정법|현재완료|수동태)')
PARTICLE_OK = re.compile(r'^(이었|였|이다|이지|이지만|이므로|형|이에요|예요|이고|이며|이라|라서|이라서|으로|로|은|는|이|가|을|를|과|와|에|에서|의|도|만|이니|인데|인|입니다|\)|,|\.|·| |$)')


GKCTX = [False]; GK_CARD = [False]


def gloss(m, seen=None, pre=''):
    if m.group('gk'): return GREEK[m.group('gk')]
    if m.group('conj2'):
        c = m.group('conj2')
        if GKCTX[0]:
            tn = re.search(r'(현재|완료) $', pre)
            if tn and c in ('분사', '수동 분사'): return GCONJ.get(tn.group(1) + ' ' + c) or GCONJ.get(c)
            if c.startswith(('바브', '와우')): return None
            return GCONJ.get(c) or GCONJ.get(c.replace('형', ''))
        return CONJ.get(c) or CONJ.get(c.replace('형', ''))
    parts = []
    st = m.group('stem')
    if seen is None or ('stem', st) not in seen:
        parts.append('기본꼴의 수동' if m.group('pas') else STEM[st])
        if seen is not None: seen.add(('stem', st))
    if m.group('conj'): parts.append(CONJ[m.group('conj')])
    if m.group('per'):
        pl = m.group('num') == '복수'
        parts.append({'1인칭': "주어는 '우리'" if pl else "주어는 '나'", '2인칭': "주어는 '너희'" if pl else "주어는 '너'", '3인칭': "주어는 '그들'" if pl else "주어는 '그'"}[m.group('per')])
    return ', '.join(parts)


def do_text(t, seen):
    out = []; last = 0; n = 0
    for m in TERM.finditer(t):
        key = m.group('gk') or m.group('conj2') or (m.group('stem'), bool(m.group('pas')), m.group('conj'))
        _pre = t[:m.start()]
        if _pre.count('(') > _pre.count(')') or _pre.count('‘') > _pre.count('’'): continue   # 괄호·따옴표 안
        tail = t[m.end():m.end() + 4]
        if t[m.end():m.end() + 1] == '(' or not PARTICLE_OK.match(tail): continue
        # 칼은 흔한 낱말(칼날)과 겹친다: 뒤에 형태 말이 붙었을 때만 문법으로 본다
        if m.group('stem') == '칼' and not (m.group('conj') or m.group('per') or m.group('pas')): continue
        if m.group('conj2') in ('완료', '분사', '부정사') and not re.search(r'[א-ת]|[가-힣]+(는|은) |형태|동사|꼴', t[max(0, m.start() - 40):m.start()]): continue
        if key in seen: continue
        _nm = m.group('gk') or m.group('conj2') or m.group('conj') or m.group('stem')
        if re.search(rf'(?<![가-힣]){_nm}(형)?(는|은|이란|란) ', t): seen.add(key); continue   # 문단이 이미 스스로 풀어 줌
        GKCTX[0] = GK_CARD[0] and not re.search(r'[א-ת]', t)
        g = gloss(m, seen, t[max(0, m.start() - 4):m.start()])
        if not g: continue
        seen.add(key)
        out.append(t[last:m.end()] + f'({g})'); last = m.end(); n += 1
    out.append(t[last:])
    return ''.join(out), n


def run(app):
    tot = 0; cards = 0
    for f in sorted(glob.glob(f'{app}/bible/nt/*.json')):
        d = json.load(open(f)); ch = False
        for cid, c in d.items():
            if not isinstance(c, dict): continue
            if c.pop('_ff', None): ch = True; continue   # 여섯 단계로 다시 쓴 카드는 이미 스스로 풀어 줌
            seen = set(); k0 = tot
            _mb = re.match(r'^n[tn]-(\d\d)-', cid); GK_CARD[0] = bool(_mb and int(_mb.group(1)) >= 40)
            for bl in c.get('bl') or []:
                for it in bl.get('it') or []:
                    ps = it.get('p') or []
                    for i, p in enumerate(ps):
                        if isinstance(p, str):
                            np_, n = do_text(p, seen)
                            if n: ps[i] = np_; tot += n
            if tot > k0: cards += 1; ch = True
        if ch: json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    return {'풀이 붙인 카드': cards, '붙인 풀이': tot}


if __name__ == '__main__':
    for line in open(sys.argv[1]): print(do_text(line.strip(), set())[0])
