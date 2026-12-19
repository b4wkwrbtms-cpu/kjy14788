#!/usr/bin/env python3
"""절 보기: python3 tqv.py 책번호 장 절 [끝절]  → 개역한글 / 원어(개역 절 번호에 맞춤, 기본형·형태) / 지금 본문(⏎=줄바꿈)  (12-19 복구판: 배포본 mz 기준)"""
import json, sys
sys.path.insert(0, '/home/claude/renewal/notes7')
import forms as F
R = '/home/claude/renewal'
b, c, v = map(int, sys.argv[1:4]); v2 = int(sys.argv[4]) if len(sys.argv) > 4 else v
krv = json.load(open(f'{R}/app/bible/krv/{b:02d}.json'))
mz = json.load(open(f'{R}/app/bible/mz/{b:02d}.json'))[c - 1]['v']
for n in range(v, v2 + 1):
    print(f'== {b} {c}:{n}')
    print('개역한글:', krv[c - 1][n - 1] if n - 1 < len(krv[c - 1]) else '(없음)')
    ws = F.words(b, c, n)
    if ws:
        print(f'원어({"히브리어/아람어" if b <= 39 else "헬라어"}):', ' '.join(w[0].replace('/', '') for w in ws))
        print('  기본형·형태:', ' | '.join(f'{w[1]} {w[2]}' + (f' ({F.he_label(w[2]) if b < 40 else F.gr_label(w[2], w[1])})' if (F.he_label(w[2]) if b < 40 else F.gr_label(w[2], w[1])) else '') for w in ws))
    print('지금:', mz[n - 1].replace('\n', '⏎') if n - 1 < len(mz) else '(없음)')
