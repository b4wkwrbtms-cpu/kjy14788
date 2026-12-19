# 신약 카드 마감 정리 꾸러미. 쓰기: python3 notes7/ntfpk.py <빌드 bible 폴더> 40 1 4  → nt/fpk/ntf40_1_4.json
import json, re, sys, os, glob, collections, difflib
R = '/home/claude/renewal'
O, b, c1, c2 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
fid = f'ntf{b}_{c1}_{c2}'
X = json.load(open(f'{O}/x/{b:02d}.json'))
ALL = {}
for f in glob.glob(f'{O}/nt/*.json'): ALL.update(json.load(open(f)))
J = re.compile(r'요약해 읽음|요약만|직접 인용 아님|확인|STEPBible|MorphGNT|SBLGNT|Bible ?Hub|biblehub|Wikipedia|위키|he/\d|\bbin\b|꾸러미|로컬|정리본|요약|작업|preceptaustin|podscripts')
TC = re.compile(r'이 카드(는|로|가|에서)|이 카드를 (보면|통해)')
notes = open(f'{R}/notes7/nt/log/_총괄판단.md').read() if os.path.exists(f'{R}/notes7/nt/log/_총괄판단.md') else ''
cards = collections.OrderedDict(); where = collections.defaultdict(list)
for c in range(c1, c2 + 1):
    for v, ls in sorted((X.get(str(c), {}).get('ln') or {}).items(), key=lambda x: int(x[0])):
        for e in ls:
            where[e[0]].append(f'{c}:{v}')
            cards.setdefault(e[0], None)
out = {'id': fid, 'b': b, '장': [c1, c2], '총괄 메모(이 범위와 관련 있으면 처리)': [l for l in notes.split('\n') if l.strip()], '카드': []}
for cid in cards:
    cd = ALL.get(cid)
    if not cd: continue
    own = cid.startswith(f'nt-{b}') or cid.startswith(f'nn-{b:02d}')
    flags = []
    for s in cd.get('src') or []:
        if J.search(str(s[0])) or (s[1] and not str(s[1]).startswith('http')): flags.append(['출처 줄', s[0][:80]])
    paras = [(sec['s'], it.get('h', ''), p) for sec in cd.get('bl') or [] for it in sec.get('it') or [] for p in it.get('p') or []]
    for s, h, p in paras:
        if TC.search(p): flags.append(['작업 말', p[:60]])
    body = ' '.join(p for s, h, p in paras if s == '본문 해설')
    if own and cd.get('k') == 'hebrew' and not re.search(r'설교|오늘 우리|우리에게|듣는 사람|삶에서', body): flags.append(['설교 단계 없음', ''])
    seen = []
    for s, h, p in paras:
        for q in seen:
            if len(p) > 40 and difflib.SequenceMatcher(None, p, q).ratio() > 0.8: flags.append(['겹친 문단', p[:50]]); break
        seen.append(p)
    for s, h, p in paras:
        if h == '이어지는 물음':
            first = [pp for ss, hh, pp in paras if hh == h][0]
            if '?' not in first[:200]: flags.append(['이어지는 물음이 물음 꼴 아님', first[:50]])
            break
    if not own and not flags: continue
    out['카드'].append({'id': cid, '이 책 카드': own, '걸린 절': where[cid], '흠': flags, '카드': cd if own or flags else None})
os.makedirs(f'{R}/notes7/nt/fpk', exist_ok=True)
json.dump(out, open(f'{R}/notes7/nt/fpk/{fid}.json', 'w'), ensure_ascii=False, indent=1)
n = collections.Counter(f[0] for x in out['카드'] for f in x['흠'])
print(fid, '카드', len(out['카드']), '이 책', sum(1 for x in out['카드'] if x['이 책 카드']), dict(n))
