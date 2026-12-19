# 원어 해설 다시 쓰기(formfix) 검사. 사용: python3 notes7/ffqa.py ffNNN
import json, sys, re, os
R = '/home/claude/renewal'; fid = sys.argv[1]
pk = json.load(open(f'{R}/notes7/ff/pk/{fid}.json'))
fp = f'{R}/notes7/formfix/{fid}.jsonl'
err = []; rows = []
if not os.path.exists(fp): err.append('formfix 파일 없음')
else:
    for i, l in enumerate(open(fp)):
        if l.strip():
            try: rows.append(json.loads(l))
            except Exception as e: err.append(f'{i + 1}번째 줄 JSON 오류 {e}')
JARGON = re.compile(r'꾸러미|점검표|작업자|총괄|formfix|[a-z_]+\.py\b|우리 자료|이번 자료|요약 도구|\d차 검토|target')
FORM = re.compile(r'(?<![가-힣])(니팔|피엘|푸알|히필|호팔|히트파엘|힛파엘|포엘|폴렐|필펠|파엘|하펠|아펠|칼 (수동 )?(완료|미완료|부정사|분사|명령형)|미완료|완료형|와익톨|바브 (연속|완료)|지시형|청유형|명령형|연계 부정사|독립 부정사|연계형|쌍수|접미 대명사|아오리스트|부정과거|과거완료|중간태|수동태|가정법|기원법|직설법|명령법|현재 분사)')
by = {}
for r in rows: by.setdefault(r.get('id'), []).append(r)
ncard = npara = 0
for c in pk['cards']:
    tg = [p['text'] for p in c['paras'] if p['target']]
    if not tg: continue
    rs = by.get(c['id'], [])
    olds = [r.get('old') for r in rs]
    for t in tg:
        if t not in olds: err.append(f"대상 문단을 내지 않음 {c['id']} [{t[:30]}…]")
    for r in rs:
        if r.get('old') not in [p['text'] for p in c['paras']]: err.append(f"old 가 꾸러미 문단과 글자 그대로 맞지 않음 {c['id']} [{str(r.get('old'))[:30]}…]")
        if 'b' not in r: err.append(f"b 없음 {c['id']}")
    new = '\n\n'.join(r.get('new') or '' for r in rs)
    if not new.strip():
        if rs: err.append(f"새 글이 비었음 {c['id']}")
        continue
    ncard += 1
    ps = [x.strip() for x in new.split('\n\n') if x.strip()]; npara += len(ps)
    for x in ps:
        if len(x) > 230: err.append(f"230자 넘는 문단 {c['id']} ({len(x)}자) [{x[:24]}…]")
        if re.search(r'(습니다|입니다|합니다)[.\"”]', re.sub(r'[“‘][^”’]*[”’]', '', x)): err.append(f"합쇼체 {c['id']}")   # 따옴표 안 본문 인용은 괜찮음
        m = JARGON.search(x)
        if m: err.append(f"작업 말 {c['id']} [{m.group(0)}]")
        if FORM.search(x) and not re.search(r'꼴|뜻|그려|보는|그래서|라는', x): err.append(f"형태 이름만 있고 풀이가 없는 문단 {c['id']} [{x[:24]}…]")
    allx = new + ' ' + ' '.join(p['text'] for p in c['paras'] if not p['target'])
    if '개역' not in allx: err.append(f"개역한글과의 비교(5단계)가 없음 {c['id']}")
    if '설교' not in new: err.append(f"'설교에서 왜 중요한가'(6단계)가 없음 {c['id']}")
    for q in re.finditer(r'켈러[^.]{0,80}[“‘]([^”’]{16,})[”’]', new): err.append(f"켈러 인용 15자 넘음 {c['id']}")
print(json.dumps({'다시 쓴 카드': ncard, '새 문단': npara, '대상 카드': sum(1 for c in pk['cards'] if any(p['target'] for p in c['paras']))}, ensure_ascii=False))
print('오류', len(err)); [print(' -', e) for e in err[:40]]
