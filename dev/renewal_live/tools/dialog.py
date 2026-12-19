# 11-29 대화 표시 자료(dg): 장마다 줄별 대화 꼴을 미리 계산해 x 파일에 넣는다. 세 앱은 이 자료만 보고 그린다.
# 줄 부호: ''(서술) · 'h'(접는 '누가 말했다' 줄) · '<꼴><쪽><색><표시>|이름|듣는 이'
#   꼴 b=말풍선(1~4줄) w=넓은 풍선(5~12줄) p=밝은 종이(13줄+) / 쪽 L·R / 색 0~5, 9=이름 모름
#   표시 s=시작 e=끝 t=속마음 y=기도 i=종이 속 대사(is 시작·ie 끝)
import json, re, os, sys, collections
NAR = set(list(range(1, 18)) + [40, 41, 42, 43, 44, 66])   # 11-29 최종안: 이야기책 23권에만 적용
BOOKS = sorted(NAR)
FIXLOG = []
APPROVED = json.load(open('/home/claude/renewal/notes5/sp_fix_approved.json'))
VERB = r'(말했다|말씀하셨다|대답했다|대답하셨다|물었다|물으셨다|외쳤다|소리쳤다|명령했다|명령하셨다|여쭈었다|전했다|부탁했다|기도했다|아뢰었다|꾸짖으셨다|간청했다|덧붙였다|외치셨다|이르셨다|부르짖었다|노래했다|빌었다|알렸다|보고했다|맹세했다|울부짖었다|고백했다|찬양했다|불렀다|부르셨다|지시했다|일렀다)\.$'
FOLDV = r'(말했다|말씀하셨다|대답했다|대답하셨다|물었다|물으셨다)\.$'
SUBJ = re.compile(r'(\S+?)(이|가|은|는|께서)(?=[ ,])')
STOP = {'하나', '누군', '마음', '그러고', '그리고', '소식', '말씀', '소리', '음성', '대답', '때', '날', '일', '말', '뒤', '다음', '이번', '하루', '아침', '저녁', '밤', '둘째', '셋째', '첫째'}
GEN = {'사람', '사람들', '자손', '백성', '여자', '남자', '종', '종들', '하인', '아들', '딸', '아들들', '딸들', '아내', '형', '형들', '동생', '무리', '지도자들', '장로들', '신하들', '부하들'}
PRO = {'그', '그들', '그분', '그녀', '이들', '그것', '우리', '나', '내', '둘', '모두', '한', '어떤', '또', '다른', '이', '누구', '아무'}
DIV = {'여호와', '하나님', '여호와 하나님', '주님', '주', '예수님', '예수', '주 여호와', '성령', '아버지 하나님'}
ALIAS = {'여호와 하나님': '하나님', '여호와': '하나님', '주 여호와': '하나님', '주님': '하나님', '주': '하나님', '예수': '예수님', '여자': '여인', '총독': '빌라도', '시어머니': '나오미', '소녀': '여자', '요람': '여호람', '요아스': '여호아스'}
def canon(n, b):
    n = n.strip()
    if b >= 40 and n in ('주님', '주'): return '예수님'
    return ALIAS.get(n, n)
def run(root, write=True):
    stat = collections.Counter()
    for b in BOOKS:
        xp, mp = f'{root}/x/{b:02d}.json', f'{root}/mz/{b:02d}.json'
        if not (os.path.exists(xp) and os.path.exists(mp)): continue
        X = json.load(open(xp)); MZ = json.load(open(mp))
        known = set()
        for cx in X.values():
            if isinstance(cx, dict):
                for ls in (cx.get('sp') or {}).values():
                    for l in ls: known.add(l[1]); known.add(l[1].split()[-1])
        known |= DIV; known -= PRO
        # 1) 책 전체 줄 목록
        L = []   # [c, n, k, text]
        for ci, ch in enumerate(MZ, 1):
            if not ch: continue
            for n, v in enumerate(ch['v'], 1):
                for k, t in enumerate(str(v).split('\n')): L.append([ci, n, k, t.strip()])
        code = [''] * len(L)
        def lab(i):
            c, n, k, _ = L[i]
            for l in ((X.get(str(c)) or {}).get('sp') or {}).get(str(n), []):
                if l[0] == k: return l
            return None
        # 2) 대사 구간 찾기
        turns = []; i = 0; N = len(L)
        while i < N:
            t = L[i][3]
            if t.startswith('“'):
                d = 0; sd = 0; j = i; broken = False
                while j < N:
                    # 대사가 열린 채로(작은따옴표 밖에서) 새 큰따옴표 줄이 또 시작하면 닫는 따옴표가 빠진 것 → 이 구간은 그대로 둔다
                    if j > i and d == 1 and sd <= 0 and L[j][3].startswith('“'): broken = True; break
                    d += L[j][3].count('“') - L[j][3].count('”'); sd += L[j][3].count('‘') - L[j][3].count('’')
                    if d <= 0: break
                    j += 1
                if broken or j >= N: stat['따옴표 짝 안 맞음(그대로 둠)'] += 1; i += 1; continue
                clean = L[j][3].endswith('”') and all(not (L[m][3].startswith('“') and m > i and False) for m in range(i, j + 1))
                if j - i > 400: i += 1; continue
                turns.append([i, j, clean]); i = j + 1
            else:
                if '“' in t:   # 서술 줄 안에 낀 대사 → 닫힐 때까지 건너뜀
                    d = t.count('“') - t.count('”'); j = i
                    while d > 0 and j + 1 < N: j += 1; d += L[j][3].count('“') - L[j][3].count('”')
                    i = j + 1
                else: i += 1
        # 3) 구간마다 화자·꼴
        info = []
        for (s, e, clean) in turns:
            if not clean: stat['섞인 줄(그대로 둠)'] += 1; continue
            n = e - s + 1; l = lab(s); who = None; fold = False; narr_names = False
            p = s - 1
            prev_is_narr = p >= 0 and code[p] == '' and not L[p][3].startswith(('“', '‘')) and L[p][0] == L[s][0] and not any(tt[0] <= p <= tt[1] for tt in turns[-40:] if tt[0] != s)
            g = None
            if prev_is_narr and re.search(VERB, L[p][3]):
                ms = SUBJ.findall(L[p][3] + ' ')
                if ms:
                    cand = ms[-1][0]
                    two = re.search(r'(\S+ ' + re.escape(cand) + r')(이|가|은|는|께서)', L[p][3])
                    if two and two.group(1) in known: g = two.group(1)
                    elif cand in known: g = cand
                    elif ms[-1][1] in ('이', '가', '께서') and len(cand) >= 2 and cand not in STOP and cand not in PRO and re.match(r'^[가-힣]+$', cand):
                        if cand in GEN:
                            g = two.group(1) if (two and not re.match(r'^(그러자|그때|그래서|그리고|그러나)', two.group(1))) else None
                        else: g = cand
                    pron = cand in PRO
                else: pron = False
                if g: who = g; narr_names = True
                elif l: who = l[1]
            elif l: who = l[1]
            if l and g and g in known and canon(g, b) != canon(l[1], b) and not (g in l[1] or l[1] in g):
                # 서술의 주어와 표시가 다를 때: 직접 검토해 승인한 곳(sp_fix_approved.json)만 서술 쪽으로 바로잡고, 나머지는 표시가 더 구체적인 이름이라 그대로 쓴다
                if [b, L[s][0], L[s][1], l[1], g] in APPROVED: stat['서술과 달라 바로잡은 표시'] += 1; l[1] = g
                else: FIXLOG.append([b, L[s][0], L[s][1], l[1], g, L[p][3][:40]]); who = l[1]
            # 접기: 같은 절 안의 단순한 줄만, 이름을 알 때만
            if prev_is_narr and who and L[p][1] == L[s][1] and re.search(FOLDV, L[p][3]) and len(L[p][3]) <= 22 and \
               re.match(r'^(그러자 |그때 |그래서 |그리고 |그러나 |그러면서 )?(\S+ )?\S+(이|가|은|는|께서)( \S+(에게|께))?( 또| 다시)? \S+\.$', L[p][3]):
                fold = True
            # 서술도 표시도 없이 바로 이어지는 대답: 앞앞 사람이 바로 붙어 있고 앞사람과 다르면 그 사람의 대답으로 본다(둘이 주고받는 자리)
            if not who and len(info) >= 2 and info[-1]['e'] == s - 1 and info[-1]['who'] and info[-2]['who'] and s - info[-2]['e'] <= 4 \
               and canon(info[-1]['who'], b) != canon(info[-2]['who'], b) and L[info[-2]['s']][0] == L[s][0]:
                who = info[-2]['who']; stat['주고받기로 읽은 대답'] += 1
            kind = 'p' if (n >= 13 or L[s][0] != L[e][0]) else ('w' if n >= 5 else 'b')
            sk = (l[3] if l and len(l) > 3 else '')
            if b not in NAR and (kind == 'p' or not who): stat['다른 책: 긴 말씀·화자 모름(그대로 둠)'] += 1; continue
            info.append(dict(s=s, e=e, n=n, who=who, fold=fold, p=p, kind=kind, sk=sk, to=(l[2] if l and len(l) > 2 else ''), tag=(who if (fold or not narr_names) else None)))
        # 4) 장마다 쪽·색
        bych = collections.defaultdict(list)
        for t in info: bych[L[t['s']][0]].append(t)
        carry = None
        for c in sorted(bych):
            side = {}; col = {}
            hasdiv = any(t['who'] and (canon(t['who'], b) in ('하나님', '예수님') or t['who'] in DIV) for t in bych[c]); alt = 0
            for t in bych[c]:
                if not t['who']: t['side'] = 'L'; t['col'] = 9; continue
                idn = canon(t['who'], b)
                if idn not in side:
                    if idn in ('하나님', '예수님') or t['who'] in DIV: side[idn] = 'L'; col[idn] = 0
                    else:
                        # 최종안: 처음 말한 사람 왼쪽, 받는 사람 오른쪽, 그 밖은 왼쪽 (하나님·예수님이 있으면 그분이 왼쪽, 첫 사람이 오른쪽)
                        side[idn] = ('R' if alt == 0 else 'L') if hasdiv else ('L' if alt != 1 else 'R')
                        alt += 1; col[idn] = 1 + (len([1 for v in col.values() if v]) % 5)
                t['side'] = side[idn]; t['col'] = col[idn]
        # 5) 줄 부호
        for t in info:
            s, e = t['s'], t['e']
            if t['fold']: code[t['p']] = 'h'; stat['접은 줄'] += 1
            fl = 't' if t['sk'] == 'thought' else ('y' if t['sk'] == 'prayer' else '')
            base = f"{t['kind']}{t['side']}{t['col']}"
            inner = False
            for m in range(s, e + 1):
                f = fl + ('s' if m == s else '') + ('e' if m == e else '')
                if t['kind'] == 'p':
                    tx = L[m][3].lstrip('“')
                    if not inner and tx.startswith('‘'):
                        inner = True; f += 'is'
                        if tx.count('‘') <= tx.count('’'): inner = False; f += 'ie'
                    elif inner:
                        f += 'i'
                        if tx.count('’') > tx.count('‘'): inner = False; f += 'ie'
                code[m] = base + f
            if t['tag'] or (t['kind'] == 'p'):
                nm = t['tag'] or t['who'] or ''
                code[s] += '|' + nm + (('|' + t['to']) if (t['kind'] == 'p' and t['to']) else '')
            stat[{'b': '말풍선', 'w': '넓은 풍선', 'p': '밝은 종이'}[t['kind']]] += 1
            if not t['who']: stat['이름 모름'] += 1
        # 6) 장별로 나눠 넣기 + 장 첫머리가 말씀 한가운데인 곳
        tmap = {}
        for t in info:
            for m in range(t['s'], t['e'] + 1): tmap[m] = t
        per = collections.defaultdict(lambda: collections.defaultdict(dict))
        first = {}
        for m, (c, n, k, _) in enumerate(L):
            if c not in first:
                first[c] = m
            if code[m]: per[c][n][k] = code[m]
        for c, cx in X.items():
            if not isinstance(cx, dict) or not c.isdigit(): continue
            cx.pop('dg', None); cx.pop('dq', None); cx.pop('dgh', None)
            ci = int(c)
            if ci in per:
                dg = {}
                for n, d in per[ci].items():
                    arr = [''] * (max(d) + 1)
                    for k, v in d.items(): arr[k] = v
                    dg[str(n)] = arr
                cx['dg'] = dg
                if b not in NAR: cx['dgh'] = 1
            m0 = first.get(ci)
            if m0 is not None and m0 in tmap and tmap[m0]['s'] < m0:
                t = tmap[m0]; sc, sn = L[t['s']][0], L[t['s']][1]
                cx['dq'] = [t['who'] or '', f'{sc}:{sn}', t['col']]; stat['말씀 한가운데서 시작하는 장'] += 1
        if write: json.dump(X, open(xp, 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(FIXLOG, open('/home/claude/renewal/notes5/sp_fixlog_rest.json', 'w'), ensure_ascii=False, indent=0)
    return stat
if __name__ == '__main__':
    print(dict(run(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/kjy14788/bible', write='--dry' not in sys.argv)))
