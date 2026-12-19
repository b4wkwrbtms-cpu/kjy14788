# 12-19 작업 환경 복구: 원어 자료(/home/claude/bw/orig/BB/CCC.json)를 공개 자료에서 다시 만든다.
# 구약: OSHB(openscriptures/morphhb, 레닌그라드 사본 WLC) — 절 번호는 WLC 그대로. 케티브·케레(<rdg>) 낱말도 모두 넣는다.
# 신약: MorphGNT(SBLGNT). 낱말 = [본문 낱말, 기본형(구약은 Strong 번호 lemma, 신약은 헬라어 기본형), 형태(구약 OSHB 코드, 신약 'POS 파싱')]
import os, re, json, glob, collections
import xml.etree.ElementTree as ET
SRC = '/home/claude/data_src'; OUT = '/home/claude/bw/orig'
OSIS = ['Gen', 'Exod', 'Lev', 'Num', 'Deut', 'Josh', 'Judg', 'Ruth', '1Sam', '2Sam', '1Kgs', '2Kgs', '1Chr', '2Chr', 'Ezra', 'Neh', 'Esth', 'Job', 'Ps', 'Prov', 'Eccl', 'Song', 'Isa', 'Jer', 'Lam', 'Ezek', 'Dan', 'Hos', 'Joel', 'Amos', 'Obad', 'Jonah', 'Mic', 'Nah', 'Hab', 'Zeph', 'Hag', 'Zech', 'Mal']
NS = '{http://www.bibletechnologies.net/2003/OSIS/namespace}'
nw = 0
for b, bk in enumerate(OSIS, 1):
    root = ET.parse(f'{SRC}/morphhb/wlc/{bk}.xml').getroot()
    ch = collections.defaultdict(dict)
    for v in root.iter(NS + 'verse'):
        _, c, vv = v.get('osisID').split('.')
        ws = []
        for w in v.iter(NS + 'w'):   # 본문 낱말과 <note><rdg> 안의 케레 낱말까지
            ws.append([''.join(w.itertext()), w.get('lemma') or '', w.get('morph') or '']); nw += 1
        ch[int(c)][str(int(vv))] = ws
    os.makedirs(f'{OUT}/{b:02d}', exist_ok=True)
    for c, d in ch.items(): json.dump(d, open(f'{OUT}/{b:02d}/{c:03d}.json', 'w'), ensure_ascii=False)
print('구약 낱말', nw)
ng = 0
for f in sorted(glob.glob(f'{SRC}/sblgnt/*-morphgnt.txt')):
    b = int(os.path.basename(f)[:2]) - 21   # 61-Mt → 40
    ch = collections.defaultdict(lambda: collections.defaultdict(list))
    for line in open(f, encoding='utf-8'):
        p = line.split()
        if len(p) < 7: continue
        bcv, pos, parse, text, word, norm, lemma = p[:7]
        ch[int(bcv[2:4])][str(int(bcv[4:6]))].append([text, lemma, f'{pos} {parse}']); ng += 1
    os.makedirs(f'{OUT}/{b:02d}', exist_ok=True)
    for c, d in ch.items(): json.dump(d, open(f'{OUT}/{b:02d}/{c:03d}.json', 'w'), ensure_ascii=False)
print('신약 낱말', ng)
