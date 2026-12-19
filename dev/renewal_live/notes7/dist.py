# 낱말 분포 색인: 성경 전체(구약·신약 따로)에서 기본형마다 몇 번, 어느 책에 나오는지.
# 쓰기: python3 notes7/dist.py            → notes7/dist_idx.json 을 만든다(한 번만, 원어 자료가 바뀌면 다시)
#       python3 notes7/dist.py 4 14       → 민수기 14장의 '분포가 눈에 띄는 낱말' 목록을 보여 준다
# mkpk.py 가 이 색인으로 꾸러미에 ch['dist'] 를 넣는다.
import json, os, sys, re, glob, collections
R = '/home/claude/renewal'; O = '/home/claude/bw/orig'; IDX = f'{R}/notes7/dist_idx.json'
GROUP = {}
for b in range(1, 6): GROUP[b] = '오경'
for b in range(6, 18): GROUP[b] = '역사서'
for b in range(18, 23): GROUP[b] = '시가서'
for b in range(23, 40): GROUP[b] = '예언서'
for b in range(40, 44): GROUP[b] = '복음서'
GROUP[44] = '사도행전'
for b in range(45, 58): GROUP[b] = '바울 서신'
for b in range(58, 66): GROUP[b] = '일반 서신'
GROUP[66] = '요한계시록'
STOP_OT = {'853', '834', '3588', '5921', '413', '4480', '3605', '1961', '559', '3808', '2063', '2088', '1931', '859', '589', '3068', '430', '1697', '6213', '1696', '935', '3318', '5414', '7200', '8085', '3117', '1121', '376', '3478', '776', '5971', '3027', '6440', '1004', '4428', '5704', '518', '3651', '369', '1571', '3541', '4100', '4325', '310', '8033', '8478', '854', '5973', '996', '6258', '389', '637', '3863', '1992', '2005', '4994', '408', '1097', '1115', '6435', '3962', '3605 a'}
STOP_NT = {'ὁ', 'καί', 'αὐτός', 'δέ', 'ἐν', 'εἰμί', 'εἰς', 'οὐ', 'ὅς', 'οὗτος', 'λέγω', 'ἐγώ', 'σύ', 'ὅτι', 'ἐκ', 'ἐπί', 'πρός', 'γάρ', 'μή', 'τις', 'τίς', 'διά', 'ἀπό', 'ἀλλά', 'πᾶς', 'ἵνα', 'ὡς', 'κατά', 'μετά', 'ἤ', 'οὖν', 'τε', 'εἰ', 'ἔχω', 'γίνομαι', 'ποιέω', 'θεός', 'κύριος', 'ἡμεῖς', 'ὑμεῖς', 'οὐδέ', 'ἐάν', 'ἄν', 'ὅστις', 'ἐκεῖνος', 'ὑπό', 'περί', 'παρά', 'ἔρχομαι', 'ὅταν', 'καθώς', 'νῦν', 'ἰδού', 'οὕτως', 'μέν', 'ἑαυτοῦ'}
def lem(b, w):
    if b <= 39:
        if w[2].startswith('HNp') or '/Np' in w[2] or w[2].startswith('ANp'): return None   # 고유명사
        x = str(w[1]).split('/')[-1].strip()
        return None if not x or x in STOP_OT or x.split(' ')[0] in STOP_OT else x
    x = str(w[1])
    if not x or x in STOP_NT or x[:1].isupper(): return None   # 헬라어 고유명사는 대문자
    return x
def build():
    idx = {'ot': {}, 'nt': {}}
    for b in range(1, 67):
        d = f'{O}/{b:02d}'
        if not os.path.isdir(d): continue
        t = 'ot' if b <= 39 else 'nt'
        for f in sorted(os.listdir(d)):
            c = int(f[:3])
            for v, ws in json.load(open(f'{d}/{f}')).items():
                for w in ws:
                    L = lem(b, w)
                    if not L: continue
                    e = idx[t].setdefault(L, {'n': 0, 'b': {}})
                    e['n'] += 1; e['b'][str(b)] = e['b'].get(str(b), 0) + 1
    json.dump(idx, open(IDX, 'w'), ensure_ascii=False)
    print('기본형 수', len(idx['ot']), len(idx['nt']))
GL = None
def gloss(L):
    global GL
    if GL is None:
        GL = {}
        try:
            for f, p in (('H', '*TBESH*'), ('G', '*TBESG*')):
                for line in open(glob.glob('/home/claude/data_src/STEPBible-Data/Lexicons/' + p)[0], encoding='utf-8'):
                    a = line.split('\t')
                    if len(a) > 6 and re.match(r'^[HG]\d{4}', a[0]):
                        GL.setdefault(a[0][:5], a[6].strip()[:40])
                        if f == 'G': GL.setdefault('g:' + a[3].strip(), a[6].strip()[:40])
        except Exception: pass
    m = re.match(r'^(\d+)', L)
    return GL.get('H%04d' % int(m.group(1)), '') if m else GL.get('g:' + L, '')
def chapter(b, c, idx=None):
    """그 장에서 분포가 눈에 띄는 낱말: [기본형, 처음 꼴, 뜻, 성경 전체 횟수, 표시들, 이 장의 원어 절들, 많이 나오는 책]"""
    idx = idx or json.load(open(IDX)); t = 'ot' if b <= 39 else 'nt'
    p = f'{O}/{b:02d}/{c:03d}.json'
    if not os.path.exists(p): return []
    here = collections.defaultdict(list); form = {}
    for v, ws in json.load(open(p)).items():
        for w in ws:
            L = lem(b, w)
            if L: here[L].append(int(v)); form.setdefault(L, w[0])
    out = []
    for L, vs in here.items():
        e = idx[t].get(L)
        if not e: continue
        n = e['n']; bk = {int(k): x for k, x in e['b'].items()}; fl = []
        if n == 1: fl.append('성경에 이곳 한 번뿐')
        elif n <= 3: fl.append(f'{"구약" if t == "ot" else "신약"} 전체 {n}번뿐')
        if n >= 2 and set(bk) == {b}: fl.append('이 책에만 나옴')
        grp = {GROUP[x] for x in bk}
        if n >= 4 and len(grp) == 1 and len(bk) > 1: fl.append(f'{GROUP[b]}에만 나옴')
        if n >= 8 and bk.get(b, 0) / n >= .5 and set(bk) != {b}: fl.append(f'절반 이상이 이 책({bk[b]}/{n})')
        if not fl: continue
        score = (0 if n == 1 else 1 if n <= 3 else 2) - len(fl)
        top = sorted(bk.items(), key=lambda z: -z[1])[:4]
        out.append((score, [L, form[L], gloss(L), n, fl, sorted(set(vs)), [f'{k}:{x}' for k, x in top]]))
    out.sort(key=lambda z: (z[0], -len(z[1][5])))
    return [x for _, x in out[:30]]
if __name__ == '__main__':
    if len(sys.argv) == 1 or not os.path.exists(IDX): build()
    if len(sys.argv) >= 3:
        for r in chapter(int(sys.argv[1]), int(sys.argv[2])): print(r)
