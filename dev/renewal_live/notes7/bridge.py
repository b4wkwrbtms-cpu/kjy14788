# 구약↔신약 고리 색인 (12-26 밤, 사용자: "신약 쓸 때 다시 구약을 읽어 보고 쓰지 않게 잘 연결시켜 놔… 바로바로 연결해 나갈 수 있도록")
# python3 bridge.py <빌드된 bible 폴더>  → nt/bridge/BB.json (신약 책마다) + nt/bridge/_ot.json (구약 절 → 신약 절)
# 두 길로 모은다: ① 교차 참조 표(서재 crossrefs, 표 수) ② 구약 카드가 글에서 직접 든 신약 장:절.  토큰 0.
import json, os, re, sys, collections
R = '/home/claude/renewal'; N = f'{R}/notes7'; L = '/home/claude/lib/cm'
OSIS = "Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev".split()
AB = '창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계'.split()
FULL = '창세기 출애굽기 레위기 민수기 신명기 여호수아 사사기 룻기 사무엘상 사무엘하 열왕기상 열왕기하 역대상 역대하 에스라 느헤미야 에스더 욥기 시편 잠언 전도서 아가 이사야 예레미야 예레미야애가 에스겔 다니엘 호세아 요엘 아모스 오바댜 요나 미가 나훔 하박국 스바냐 학개 스가랴 말라기 마태복음 마가복음 누가복음 요한복음 사도행전 로마서 고린도전서 고린도후서 갈라디아서 에베소서 빌립보서 골로새서 데살로니가전서 데살로니가후서 디모데전서 디모데후서 디도서 빌레몬서 히브리서 야고보서 베드로전서 베드로후서 요한일서 요한이서 요한삼서 유다서 요한계시록'.split()
NAME = {}
for i, (a, f) in enumerate(zip(AB, FULL), 1): NAME[a] = i; NAME[f] = i
NAME.update({'요한 계시록': 66, '계시록': 66, '시': 19})
ALT = '|'.join(sorted(map(re.escape, NAME), key=len, reverse=True))
REF = re.compile(rf'(?<![가-힣])({ALT})\s?(\d+)(?:편|장)?\s?:\s?(\d+)(?:\s?[–\-~]\s?(\d+))?((?:\s?[,;·]\s?(?:\d+:)?\d+(?:\s?[–\-~]\s?\d+)?)*)')
def refs(t):
    out = []
    for m in REF.finditer(t):
        b, c = NAME[m.group(1)], int(m.group(2)); out.append((b, c, int(m.group(3)), int(m.group(4) or m.group(3))))
        for x in re.finditer(r'(?:(\d+):)?(\d+)(?:\s?[–\-~]\s?(\d+))?', m.group(5) or ''):
            if x.group(1): c = int(x.group(1))
            out.append((b, c, int(x.group(2)), int(x.group(3) or x.group(2))))
    return out
def osis(s):
    m = re.match(r'(\w+)\.(\d+)\.(\d+)(?:-(?:\w+\.)?(?:(\d+)\.)?(\d+))?$', s)
    if not m or m.group(1) not in OSIS: return None
    return OSIS.index(m.group(1)) + 1, int(m.group(2)), int(m.group(3)), int(m.group(5) or m.group(3)) if not m.group(4) else int(m.group(3))
def ko(b, c, v, v2=None): return f'{AB[b-1]} {c}:{v}' + (f'–{v2}' if v2 and v2 != v else '')
def text_of(cd):
    t = [cd.get('t', ''), cd.get('s', '')]
    def walk(o):
        if isinstance(o, str): t.append(o)
        elif isinstance(o, list): [walk(x) for x in o]
        elif isinstance(o, dict): [walk(x) for k, x in o.items() if k not in ('k', 'b', 'l')]
    walk(cd.get('bl')); walk(cd.get('src')); return '\n'.join(t)
def build(B):
    ver = json.load(open(f'{N}/nt/verified.json'))
    mz = {}; 
    def txt(b, c, v):
        if b not in mz: mz[b] = json.load(open(f'{B}/mz/{b:02d}.json'))
        try: return mz[b][c-1]['v'][v-1].replace('\n', ' ')
        except Exception: return ''
    # 구약 절 → 카드
    home = collections.defaultdict(list); cards = {}
    for b in range(1, 40):
        try: X = json.load(open(f'{B}/x/{b:02d}.json')); C = json.load(open(f'{B}/nt/{b:02d}.json'))
        except Exception: continue
        cards.update(C)
        for c, xc in X.items():
            if not isinstance(xc, dict): continue
            for v, ls in (xc.get('ln') or {}).items():
                for l in ls:
                    if l[0] in C: home[(b, int(c), int(v))].append((l[0], l[1]))
    def brief(cid, term, b, c):
        cd = cards[cid]; big = bool(cd.get('bl'))
        return {'id': cid, '밑줄': term, 't': cd.get('t', ''), '요점': (cd.get('s') or '')[:160], '큰 카드': big, '검증 마침': str(c) in ver.get(str(b), {})}
    out = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(lambda: {'구약 구절': [], '이 절을 직접 든 구약 카드': []})))
    ot = collections.defaultdict(list)
    # ① 교차 참조 표: 신약 절 → 구약 절 (양쪽 방향 표를 합침)
    votes = collections.Counter()
    for bi, name in enumerate(OSIS, 1):
        d = f'{L}/crossrefs/{name}'
        if not os.path.isdir(d): continue
        for f in os.listdir(d):
            c = int(f[:-5])
            for v, ls in json.load(open(f'{d}/{f}')).items():
                for s, n in ls:
                    o = osis(s)
                    if not o: continue
                    a, z = (bi, c, int(v)), o
                    if (a[0] >= 40) == (z[0] >= 40): continue
                    nt_, ot_ = (a, z) if a[0] >= 40 else (z[:3], a + (a[2],))
                    if a[0] < 40: nt_ = z[:3]; ot_ = (a[0], a[1], a[2], a[2])
                    else: ot_ = z
                    k = (nt_, ot_[:3]); votes[k] = max(votes[k], n)
                    votes[(nt_, ot_[:3], 'end')] = max(votes[(nt_, ot_[:3], 'end')], ot_[3])
    for k, n in votes.items():
        if len(k) == 3 or n < 5: continue
        (nb, nc, nv), (ob, oc, ov) = k; e = votes[(k[0], k[1], 'end')]
        cs = sorted({x for vv in range(ov, max(ov, e) + 1) for x in home.get((ob, oc, vv), [])}, key=lambda x: (not cards[x[0]].get('bl'), x[0]))
        _s = set(); cs = [x for x in cs if not (x[0] in _s or _s.add(x[0]))]   # 같은 카드가 두 밑줄로 걸려 있어도 한 번만
        out[nb][nc][nv]['구약 구절'].append({'자리': ko(ob, oc, ov, e), '표': n, '우리 본문': ' '.join(txt(ob, oc, vv) for vv in range(ov, min(max(ov, e), ov + 3) + 1))[:260], '카드': [brief(i, t, ob, oc) for i, t in cs[:4]]})
        ot[f'{ob}:{oc}:{ov}'].append([ko(nb, nc, nv), n])
    # ② 구약 카드가 직접 든 신약 장:절
    seen = set()
    for (b, c, v), ls in home.items():
        for cid, term in ls:
            for (rb, rc, r1, r2) in refs(text_of(cards[cid])):
                if rb < 40: continue
                for rv in range(r1, min(r2, r1 + 12) + 1):
                    if (cid, rb, rc, rv) in seen: continue
                    seen.add((cid, rb, rc, rv))
                    out[rb][rc][rv]['이 절을 직접 든 구약 카드'].append(dict(brief(cid, term, b, c), 자리=ko(b, c, v)))
                    if [ko(rb, rc, rv), 'card'] not in ot[f'{b}:{c}:{v}']: ot[f'{b}:{c}:{v}'].append([ko(rb, rc, rv), 'card'])
    os.makedirs(f'{N}/nt/bridge', exist_ok=True); stat = {}
    for b in out:
        for c in out[b]:
            for v in out[b][c]:
                e = out[b][c][v]; e['구약 구절'].sort(key=lambda r: -r['표']); e['구약 구절'] = e['구약 구절'][:6]
                e['이 절을 직접 든 구약 카드'].sort(key=lambda r: (not r['검증 마침'], not r['큰 카드'])); e['이 절을 직접 든 구약 카드'] = e['이 절을 직접 든 구약 카드'][:8]
        json.dump(out[b], open(f'{N}/nt/bridge/{b:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
        stat[AB[b-1]] = [sum(len(x) for x in out[b].values()), sum(1 for c in out[b].values() for e in c.values() if e['이 절을 직접 든 구약 카드'])]
    json.dump(ot, open(f'{N}/nt/bridge/_ot.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    return stat
def for_part(b, c, vs):
    try: d = json.load(open(f'{N}/nt/bridge/{b:02d}.json')).get(str(c), {})
    except Exception: return {}
    return {str(v): d[str(v)] for v in vs if str(v) in d}
if __name__ == '__main__':
    s = build(sys.argv[1]); print('신약 책: [구약 고리가 있는 절, 구약 카드가 직접 든 절]'); print(json.dumps(s, ensure_ascii=False))
