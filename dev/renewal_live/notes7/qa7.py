import json, sys, os, re, glob
R = '/home/claude/renewal'; bid = sys.argv[1]
pk = json.load(open(f'{R}/notes7/pk/{bid}.json')); err = []; st = {}
V = {(ch['b'], ch['c'], v['v']): ' '.join(v['lines']) for ch in pk['chapters'] for v in ch['verses']}
LN = {(ch['b'], ch['c'], v['v']): v['lines'] for ch in pk['chapters'] for v in ch['verses']}
NEW = int(bid[2:]) >= 65   # 12-07 점검 뒤 추가한 검사는 sw0065 부터
_BOOKS = set(json.load(open('/home/claude/renewal/book_names.json'))) | set('창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계'.split())
JARGON = re.compile(r'꾸러미|우리 자료|이번 자료|점검표|작업자|기준서|총괄이|[a-z_]+\.py\b|krv_bin|\d차 검토|요약 도구|원고[는가도]? [^.“‘]{0,14}(없|못 찾)')
NAMES = {'칼뱅': ['칼뱅', 'Calvin'], '매튜 헨리': ['헨리', 'Henry'], '웨슬리': ['웨슬리', 'Wesley'], '스펄전': ['스펄전', 'Spurgeon'], '루터': ['루터', 'Luther'],
         '아우구스티누스': ['아우구스티누스', 'August'], '카일': ['카일', 'Keil'], '델리치': ['델리치', 'Delitzsch'], '라시': ['라시', 'Rashi'], '탈무드': ['탈무드', 'Talmud'],
         '미드라시': ['미드라시', 'Midrash', 'Rabbah'], '엘리콧': ['엘리콧', 'Ellicott'], '벤슨': ['벤슨', 'Benson'], '바네스': ['바네스', 'Barnes'], '클라크': ['클라크', 'Clarke'],
         '존 길': ['길', 'Gill'], '요세푸스': ['요세푸스', 'Joseph'], '필론': ['필론', 'Philo'], '크리소스토무스': ['크리소스토무스', 'Chrysostom'], '오리게네스': ['오리게네스', 'Origen'],
         '람반': ['람반', 'Ramban', 'Nachmanides'], '이븐 에스라': ['이븐 에스라', 'Ibn Ezra'], '로이드존스': ['로이드존스', 'Lloyd']}
cp = f'{R}/notes7/check/{bid}.json'
if not os.path.exists(cp): err.append('점검표 없음')
else:
    try: ck = json.load(open(cp))
    except Exception as e: ck = []; err.append(f'점검표 JSON 오류 {e}')
    st['점검표'] = len(ck)
    for i in ck:
        h = str(i.get('handle', ''))
        if not h: err.append(f"handle 없음 {i.get('c')}:{i.get('v')} {i.get('term')}")
        if h.startswith('card:') and not os.path.exists(f"{R}/notes3/out/{h[5:]}.json"): err.append(f'카드 파일 없음 {h}')
        if i.get('kp') and not h.startswith(('card:', 'have:')): err.append(f"kp 항목인데 카드 없음 {i.get('c')}:{i.get('v')} {i.get('term')}")
        if i.get('type') not in ('낯선 말', '그림', '이유', '원어'): err.append(f"type 틀림 {i.get('type')}")
    seen = {(i.get('b'), i.get('c'), i.get('v')) for i in ck}
    st['점검한 절'] = len(seen); st['전체 절'] = len(V)
    # 이 장에 걸린 기존 카드에 독자에게 보이는 작업 용어가 남았는데 cardfix 로 내지 않았으면 오류
    if NEW:
        try:
            _pk = json.load(open(f'{R}/notes7/pk/{bid}.json'))
            _fx = ''.join(open(f).read() for f in glob.glob(f'{R}/notes7/cardfix/{bid}.jsonl'))
            for _ch in _pk['chapters']:
                _nt = json.load(open(f"{R}/app/bible/nt/{_ch['b']:02d}.json"))
                _ids = {c[0] for v in _ch['verses'] for c in v.get('cards') or []}
                for _id in _ids:
                    _o = _nt.get(_id)
                    if isinstance(_o, dict) and re.search(r'\d차 검토', json.dumps([_o.get('s'), _o.get('bl')], ensure_ascii=False)) and _id not in _fx:
                        err.append(f"기존 카드 {_id} 에 작업 용어('N차 검토')가 남아 있음 — cardfix 로 그 문장을 고쳐 내요")
        except Exception as _e: err.append(f'작업 용어 검사 실패 {_e}')
    for _ch in pk['chapters']:
        for _m in _ch.get('must') or []:
            if not any(str(x.get('must', '')) == _m['id'] and str(x.get('handle', '')).startswith(('card:', 'have:')) for x in ck):
                err.append(f"꼭 다룰 것 {_m['id']}({_m['b']}:{_m['c']}:{_m['v']}) 이 점검표에 없음 — 그 절 항목에 \"must\":\"{_m['id']}\" 를 붙이고 카드로 처리해요")
    if len(seen) < len(V): err.append(f"점검표에 없는 절 {len(V) - len(seen)}개 — 절마다 한 항목 이상(설명할 것이 없으면 handle 'none(이유)')")
nc = nl = big = 0
for (b, c) in {(ch['b'], ch['c']) for ch in pk['chapters']}:
    for f in glob.glob(f'{R}/notes3/out/sw-{b:02d}-{c:03d}-*.json'):
        try: o = json.load(open(f))
        except Exception as e: err.append(f'카드 JSON 오류 {f}'); continue
        k = (o.get('b'), o.get('c'), o.get('v'))
        if k not in V: err.append(f"절 없음 {o.get('id')}"); continue
        if not any(o.get('term', '\0') in l for l in LN[k]): err.append(f"term 이 그 절 한 줄 안에 없음 {o.get('id')} [{o.get('term')}]")
        if o.get('link'):
            nl += 1; w = str(o.get('why') or '').strip()
            if NEW and not re.search(r'요[.!?”"’\')]*$', w): err.append(f"연결 카드 why 는 독자가 읽는 해요체 문장이어야 함 {o.get('id')} [{w[:30]}]")
            _lt = f"{R}/notes3/out/{o.get('link')}.json"
            if os.path.exists(_lt) and json.load(open(_lt)).get('link'): err.append(f"연결 카드가 또 다른 연결 카드를 가리킴 {o.get('id')} → {o.get('link')} — 그 카드가 가리키는 원래 카드로 바로 이어요")
            if NEW and JARGON.search(w): err.append(f"연결 설명에 작업 용어 {o.get('id')} [{JARGON.search(w).group(0)}]")
            continue
        nc += 1; big += bool(o.get('deep'))
        txt = json.dumps([o.get('core'), o.get('body'), o.get('deep')], ensure_ascii=False)
        if re.search(r'(습니다|입니다|합니다)[.\"]', txt): err.append(f"합쇼체 {o.get('id')}")
        def _ok(m):
            pre = txt[max(0, m.start() - 4):m.start()]
            w_ = re.search(r'([가-힣]+)\s?$', txt[max(0, m.start() - 12):m.start()])
            if w_ and w_.group(1) in ('히브리어', '헬라어', '칠십인역', '번호', '마소라'): return True
            if re.search(r'미쉬나|탈무드|토세프타|랍바|미드라시|예루살렘 탈무드', txt[max(0, m.start() - 25):m.start()]): return True   # 유대 문헌 장절
            if w_: return w_.group(1) in _BOOKS or any(w_.group(1).endswith(b_) for b_ in _BOOKS if len(b_) >= 2)
            if re.search(r'[\d;–\-]\s?$', pre): return True
            return bool(re.search(r'\d,\s?$', pre))   # 쉼표는 앞이 숫자일 때만(레 1:2, 3:4)
        bare = [m.group(0) for m in re.finditer(r'\d{1,3}:\d{1,3}', txt) if not _ok(m)]
        if bare: err.append(f"책 이름 없는 장:절 {o.get('id')} {bare[:3]}")
        _dup = re.search(r'(?<![가-힣])(창|출|레|민|신|수|삿|룻|삼상|삼하|왕상|왕하|대상|대하|스|느|에|욥|시|잠|전|아|사|렘|애|겔|단|호|욜|암|옵|욘|미|나|합|습|학|슥|말|마|막|눅|요|행|롬|고전|고후|갈|엡|빌|골|살전|살후|딤전|딤후|딛|몬|히|약|벧전|벧후|요일|요이|요삼|유|계) \1 \d', txt)
        if _dup: err.append(f"책 이름 겹침 {o.get('id')} [{_dup.group(0)}]")
        if not o.get('core') or not o.get('body') or not o.get('title'): err.append(f"빠진 항목 {o.get('id')}")
        if NEW:
            rd = json.dumps([o.get('title'), o.get('core'), o.get('body'), o.get('deep'), o.get('alsow')], ensure_ascii=False)
            m = JARGON.search(rd)
            if m: err.append(f"독자가 읽는 글에 작업 용어 {o.get('id')} [{m.group(0)}] — 자료가 있고 없음은 memo 에만")
            for a in o.get('also') or []:
                if isinstance(a, str) and not (o.get('alsow') or {}).get(a): err.append(f"also 에 건 절의 설명(alsow) 없음 {o.get('id')} {a}")
            src = json.dumps(o.get('src') or [], ensure_ascii=False)
            for nm, keys in NAMES.items():
                if re.search(r'(?<![가-힣])' + nm + r'(은|는|이|가|도|의 (주석|읽기|설명|풀이|말)|에 따르면|에 의하면|처럼)', txt) and not any(k in src for k in keys):
                    err.append(f"‘{nm}’ 이름을 썼는데 출처(src)에 없음 {o.get('id')} — 직접 확인했으면 src 에 적고, 아니면 이름을 뺌")
            for sent in re.split(r'(?<=[.?!])\s+|\\n|", "', txt):
                if '켈러' in sent:
                    for q in re.finditer(r'[“‘]([^”’“‘]+)[”’]', sent):
                        if len(q.group(1)) > 15 and not re.search(r'[가-힣]{1,5} ?\d+:\d+', sent[q.end():q.end() + 24]): err.append(f"켈러 문장 속 따옴표가 15자를 넘음 {o.get('id')} [{q.group(1)[:20]}…] — 따옴표 없이 내 말로 풀어 씀")
# 12-12 사용자: 문단을 나눠 가독성 있게(MASTER 15절) — sw0172 부터 긴 문단은 오류
if int(bid[2:]) >= int(os.environ.get("QA_FROM", 172)):
    for f in sorted(glob.glob(f'{R}/notes3/out/sw-*.json')):
        if not any(f.split('/')[-1].startswith(f'sw-{ch["b"]:02d}-{ch["c"]:03d}-') for ch in pk['chapters']): continue
        o = json.load(open(f))
        if o.get('link'): continue
        if len(str(o.get('core') or '')) > 320: err.append(f"요점(core)이 320자를 넘음 {o.get('id')} ({len(o['core'])}자) — 두 문장 안팎으로 줄이거나 빈 줄로 나눔")
        _ps = [x for x in (o.get('body') or []) if isinstance(x, str)] + [x for d in (o.get('deep') or []) if isinstance(d, dict) for x in (d.get('p') or []) if isinstance(x, str)]
        for x in _ps:
            if len(x) > 230: err.append(f"230자 넘는 문단 {o.get('id')} ({len(x)}자) [{x[:24]}…] — 한 문단 한 생각으로 나눔")
        if o.get('k') == 'hebrew':
            _all = ' '.join(_ps)
            if '개역' not in _all: err.append(f"원어 카드에 개역한글과의 비교(5단계)가 없음 {o.get('id')}")
            if '설교' not in _all: err.append(f"원어 카드에 '설교에서 왜 중요한가'(6단계)가 없음 {o.get('id')}")
        for x in _ps:
            if re.search(r'(?<![가-힣])(니팔|피엘|푸알|히필|호팔|히트파엘|칼 (완료|미완료|부정사|분사|명령형)|미완료|아오리스트|중간태)', x) and not re.search(r'뜻|그래서|그려|보여|라는|꼴이라|꼴로|말해', x):
                err.append(f"문법 이름만 있고 뜻 풀이가 없는 문단 {o.get('id')} [{x[:24]}…] — '그래서 여기서는 ~라는 뜻이에요'를 붙임")
    for f in glob.glob(f'{R}/notes7/vnfix/{bid}.jsonl'):
        for l in open(f):
            if l.strip():
                o = json.loads(l)
                for x in str(o.get('t') or '').split('\n\n'):
                    if len(x) > 230: err.append(f"230자 넘는 절 풀이 문단 {o.get('c')}:{o.get('v')} ({len(x)}자) — 빈 줄로 나눔")
st['켈러 지점'] = sum(1 for f in glob.glob(f'{R}/notes3/out/sw-*.json') if any(f.split('/')[-1].startswith(f'sw-{ch["b"]:02d}-{ch["c"]:03d}-') for ch in pk['chapters']) and json.load(open(f)).get('kp')); st['새 카드'] = nc; st['큰 카드'] = big; st['연결'] = nl
# 12-12: 이 장의 절 풀이(vn) 가운데 '우리 본문' 말(now)이 지금 본문에 없는 옛 말이면 vnfix(now2 또는 drop)로 내야 해요 (sw0155 부터)
if int(bid[2:]) >= 155:
    try:
        _vf = [json.loads(l) for f in glob.glob(f'{R}/notes7/vnfix/{bid}.jsonl') for l in open(f) if l.strip()]
        _gl = lambda t: re.sub(r'\([^()]{1,30}\)', '', t).replace('\n', ' ')
        for _ch in pk['chapters']:
            _x = json.load(open(f"{R}/app/bible/x/{_ch['b']:02d}.json")).get(str(_ch['c'])) or {}
            _mz = json.load(open(f"{R}/app/bible/mz/{_ch['b']:02d}.json"))[_ch['c'] - 1]
            for _v, _ms in (_x.get('vn') or {}).items():
                if not _v.isdigit() or int(_v) > len(_mz['v']): continue
                _raw = _mz['v'][int(_v) - 1]
                for _m in _ms:
                    _n = _m.get('now')
                    if not _n or _gl(_n) in _gl(_raw) or _n.replace('\n', ' ') in _raw.replace('\n', ' '): continue
                    if any(str(o.get('v')) == _v and o.get('now') == _n and (o.get('now2') or o.get('drop')) for o in _vf): continue
                    err.append(f"절 풀이의 '우리 본문' 말이 지금 본문에 없음 {_ch['c']}:{_v} [{_n[:20]}] — vnfix 에 now2(지금 말) 또는 drop 으로 내요")
    except Exception as _e: err.append(f'옛 절 풀이 검사 실패 {_e}')
for d in ('gloss', 'sp', 'tq'):
    p = f'{R}/notes7/{d}/{bid}.jsonl'; n = 0
    if os.path.exists(p):
        for l in open(p):
            if l.strip():
                try: json.loads(l); n += 1
                except Exception: err.append(f'{d} 줄 JSON 오류')
    st[d] = n
print(json.dumps(st, ensure_ascii=False)); print('오류', len(err)); [print(' -', e) for e in err[:40]]
