# 장별 검증(ntv) 꾸러미: 이번에 새로 쓴 글(보강·마감 정리·새 카드)과 기계가 잡은 흠, 일반화 문장을 장 범위별로 모은다.
# 쓰기: python3 notes7/ntvpk.py <빌드 bible> 40 1 4   → nt/vpk/ntv40_1_4.json
import json, re, sys, os, glob, collections
R = '/home/claude/renewal'
O, b, c1, c2 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
fid = f'ntv{b}_{c1}_{c2}'
X = json.load(open(f'{O}/x/{b:02d}.json')); MZ = json.load(open(f'{O}/mz/{b:02d}.json'))
ALL = {}
for f in sorted(glob.glob(f'{O}/nt/*.json')): ALL.update(json.load(open(f)))
OWN = json.load(open(f'{O}/nt/{b:02d}.json'))
GEN = re.compile(r'모두|늘 |언제나|항상|같은 꼴|처음|유일|오직|한 번도|번 모두|뿐이에요|뿐이고|마태만|에만 나와|에만 쓰|만 쓰여|만 쓰였|전부|하나도|결코|반드시|틀림없|분명히|써 왔|이어져 왔|모든 ')
HEAR = re.compile(r'설교도 있어요|설교자도 있어요|주석가들도|학자들은|학자들도|했다고 해요|한다고 해요|라고들 해요|다고 봐요|이라고 봐요')
NAMES = ['칼뱅', '루터', '웨슬리', '스펄전', '켈러', '로이드존스', '매튜 헨리', '아우구스티누스', '크리소스토모스', '크리소스토무스', '아퀴나스', '마이어', '메이어', '벵겔', '반스', '엘리콧', '예레미아스', '버미스', '히에로니무스', '오리게네스', '이레네우스', '테르툴리아누스', '본회퍼', '매클래런', '카슨', '프랜스', '키너', '데이비스', '앨리슨', '풀핏', '제이미슨', '벤슨', '클라크', '아타나시우스', '유스티누스', '유세비우스', '안셀무스', '오웬', '츠빙글리', '베자', '장진명', '유기성', '셸베르트', '슈바이처', '트렌치', '브루스']


def chap(cid):
    m = re.match(r'^n[tn]-%02d-0*(\d+)-' % b, cid)
    return int(m.group(1)) if m else None


# 이번에 쓴 글: 보강(ntk)·마감 정리(ntf) 줄
NEWTXT = collections.defaultdict(list)
for kind in ('add', 'cfix', 'new'):
    for f in sorted(glob.glob(f'{R}/notes7/nt/{kind}/nt[kfw]{b}*.jsonl')):
        bid = os.path.basename(f)[:-6]
        for l in open(f):
            if not l.strip(): continue
            r = json.loads(l)
            if kind == 'add':
                for p in r.get('p') or []: NEWTXT[r['id']].append((bid, f'보탠 문단 「{r.get("h")}」', p))
            elif kind == 'cfix':
                if r.get('new'): NEWTXT[r['id']].append((bid, '고친 문장', r['new']))
            elif not r.get('link'):
                NEWTXT[f'new:{r["c"]}:{r["v"]}:{r["term"]}'].append((bid, '새 카드 전문', json.dumps(r['card'].get('bl'), ensure_ascii=False)[:200]))
# 새 카드 id 찾기(빌드 id): 새 카드 = nn- 이고 그 절 ln 에 걸림
newcards = [k for k in OWN if k.startswith(f'nn-{b:02d}') and c1 <= (chap(k) or 0) <= c2]
ln_ids = set(e[0] for c in range(c1, c2 + 1) for ls in (X.get(str(c), {}).get('ln') or {}).values() for e in ls)
cards = []
for cid in sorted(ln_ids | set(newcards)):
    cd = ALL.get(cid)
    if not cd: continue
    ch = chap(cid)
    own_here = ch is not None and c1 <= ch <= c2
    paras = [(sec['s'], it.get('h', ''), p) for sec in cd.get('bl') or [] for it in sec.get('it') or [] for p in it.get('p') or []]
    body = ' '.join(p for _, _, p in paras); src = ' '.join(str(s[0]) for s in cd.get('src') or [])
    new_pieces = [x for x in NEWTXT.get(cid, [])]
    is_new_card = cid in newcards and cid.startswith('nn-') and any(k.startswith('new:') for k in NEWTXT)  # 이번 보강의 새 카드 여부는 아래에서 판정
    flags = []
    for n in NAMES:
        if re.search(r'(?<![가-힣])' + re.escape(n) + r'(?=[은는이가의도와과,·\s])', body) and n not in src: flags.append(f'본문에 이름이 있는데 출처 칸에 없음: {n}')
    for s_, h_, p in paras:
        for m in HEAR.finditer(p): flags.append('전해 들은 말투/누구인지 없는 인용: …' + p[max(0, m.start() - 40):m.end()] + '…')
    gen = []
    newset = [t for _, _, t in new_pieces]
    for s_, h_, p in paras:
        isnew = any(p[:40] in t or t[:40] in p for t in newset) or (cid.startswith('nn-') and own_here)
        if isnew:
            for sent in re.split(r'(?<=[.?!])\s+', p):
                if GEN.search(sent): gen.append(sent)
    if not (own_here or flags or new_pieces): continue
    cards.append({'id': cid, '이 범위 카드': own_here, '새 카드인가': cid.startswith('nn-') and own_here, '이번에 쓴 글(보강·마감 정리 줄)': [[a, w, t] for a, w, t in new_pieces],
                  '기계가 잡은 흠': flags, '일반화 문장(반드시 원문 대조)': gen, '카드 전문(지금 빌드)': cd})
verses = {str(c): MZ[c - 1]['v'] for c in range(c1, c2 + 1)}
out = {'id': fid, 'b': b, '장': [c1, c2], '지금 본문': verses, '카드': cards}
os.makedirs(f'{R}/notes7/nt/vpk', exist_ok=True)
json.dump(out, open(f'{R}/notes7/nt/vpk/{fid}.json', 'w'), ensure_ascii=False, indent=1)
print(fid, '카드', len(cards), '새 카드', sum(1 for x in cards if x['새 카드인가']), '이번에 쓴 글 있는 카드', sum(1 for x in cards if x['이번에 쓴 글(보강·마감 정리 줄)']),
      '흠', sum(len(x['기계가 잡은 흠']) for x in cards), '일반화 문장', sum(len(x['일반화 문장(반드시 원문 대조)']) for x in cards))
