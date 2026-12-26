# 보강 꾸러미. python3 notes7/ntbpk.py i 41 1  → IVP 보강(nti41001)   /   python3 notes7/ntbpk.py l 41 1 → 근거 장부(ntl41001)
# 지금 배포본(app/bible)을 본다. 카드 전문은 넣지 않는다(필요한 카드만 card.py 로 연다).
import json, re, sys, os, subprocess, glob
R = '/home/claude/renewal'; sys.path.insert(0, f'{R}/notes7')
import ivpx, srcsent
kind, b, c = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
BUILD = sys.argv[4] if len(sys.argv) > 4 else f'{R}/app/bible'
BN = json.load(open(f'{R}/book_names.json'))
ALL = {}
for f in glob.glob(f'{BUILD}/nt/*.json'): ALL.update(json.load(open(f)))
x = json.load(open(f'{BUILD}/x/{b:02d}.json')); mz = json.load(open(f'{BUILD}/mz/{b:02d}.json'))
own = sorted(k for k in ALL if re.match(rf'n[tn]-{b:02d}-0*{c}-', k))
os.makedirs(f'{R}/notes7/nt/bpk', exist_ok=True)
if kind == 'i':
    ex = ivpx.ivp_excerpts(b, c)
    os.makedirs('/home/claude/private/ivp/img', exist_ok=True)
    for e in ex:
        p = e['쪽']; png = f'/home/claude/private/ivp/img/{p:04d}.png'
        if not os.path.exists(png):
            subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', '110', '-gray', '-png', '-singlefile', '/home/claude/private/ivp/ivp.pdf', png[:-4]], check=True)
        e['쪽 그림(이것을 읽는다)'] = png; e.pop('쪽 전체', None)
        t = e.pop('대목'); hits = [m.start() for m in re.finditer(rf'{c}\s*[:：]\s*\d', t)]
        mid = hits[0] if hits else len(t) // 2
        e['스캔 글 조각(쪽에서 자리 찾기용, 글자가 깨져 있음)'] = t[max(0, mid - 110):mid + 130]
    ln = x[str(c)].get('ln', {})
    def brief(cid):
        cd = ALL.get(cid) or {}
        d = {'id': cid, '제목': cd.get('t'), '자리': cd.get('l'), '이 책 카드': cid in own}
        return d
    def full(cid):
        cd = ALL[cid]
        return {'id': cid, '제목': cd.get('t'), '자리': cd.get('l'), '요점': cd.get('s'), '소제목': [it.get('h') or '본문 해설' for s in cd.get('bl') or [] for it in s.get('it') or []],
                '출처 칸의 IVP 항목': [y[0] for y in cd.get('src') or [] if '성경신학사전' in str(y[0])]}
    pk = {'id': f'nti{b}{c:03d}', 'b': b, 'c': c, '책': BN[b - 1],
          '지금 본문': {str(i + 1): t for i, t in enumerate(mz[c - 1]['v'])},
          'IVP 대목': ex,
          '절별 카드': {v: [dict(brief(e[0]), 밑줄=e[1]) for e in es] for v, es in sorted(ln.items(), key=lambda a: int(a[0]))},
          '이 장 카드(글을 넣을 수 있는 카드)': [full(k) for k in own], '카드 여는 법': 'python3 /home/claude/renewal/notes7/card.py <카드 id>'}
else:
    sents = []; n = 0
    for k in own:
        for sec, h, s, ns in srcsent.named(ALL[k]):
            n += 1; sents.append({'n': n, 'card': k, '자리': f'{sec}/{h}' if h else sec, 'sent': s, '이름': ns})
    pk = {'id': f'ntl{b}{c:03d}', 'b': b, 'c': c, '책': BN[b - 1], '문장': sents,
          '출처 칸': {k: ALL[k].get('src') for k in own},
          '로컬 자료': {'켈러 원고': '/home/claude/private/keller/txt', '장진명·유기성 설교': '/home/claude/private/sermons', 'IVP 쪽 그림': '/home/claude/private/ivp/img/NNNN.png (없으면 pdftoppm -f N -l N -r 110 -gray -png -singlefile /home/claude/private/ivp/ivp.pdf 출력이름)', '원문': '/home/claude/bw/orig/BB/CCC.json'},
          '카드 여는 법': 'python3 /home/claude/renewal/notes7/card.py <카드 id>'}
out = f"{R}/notes7/nt/bpk/{pk['id']}.json"
json.dump(pk, open(out, 'w'), ensure_ascii=False, indent=1)
print(out, len(open(out).read()), '자', '| 대목' if kind == 'i' else '| 문장', len(pk.get('IVP 대목') or pk.get('문장') or []))
