#!/usr/bin/env python3
"""사전 요약(STEPBible TBESH·TBESG, CC BY): python3 lex.py H1234 | G2673 | name Hosea   (12-19 복구판)"""
import sys, re, glob
D = '/home/claude/data_src/STEPBible-Data/Lexicons'
FH = glob.glob(f'{D}/TBESH*.txt')[0]; FG = glob.glob(f'{D}/TBESG*.txt')[0]
def clean(s): return re.sub(r'<[^>]+>', ' ', s).replace('  ', ' ').strip()
def show(cols):
    print(f'{cols[0]} | {cols[3]} ({cols[4]}) | {cols[5]} | {cols[6]}')
    if len(cols) > 7: print('   ', clean(cols[7])[:900])
args = sys.argv[1:]
if args and args[0] == 'name':
    q = ' '.join(args[1:]).lower(); n = 0
    for f in (FH, FG):
        for l in open(f, encoding='utf-8'):
            c = l.rstrip('\n').split('\t')
            if len(c) > 6 and re.match(r'^[HG]\d', c[0]) and q in c[6].lower() and 'N:N' in c[5].replace('H:', '').replace('G:', 'N:'):
                show(c); n += 1
                if n > 12: sys.exit()
    sys.exit()
for a in args:
    a = a.upper(); f = FH if a.startswith('H') else FG
    num = a[0] + a[1:].zfill(4); hit = 0
    for l in open(f, encoding='utf-8'):
        c = l.rstrip('\n').split('\t')
        if c and (c[0] == num or c[0].startswith(num) and not c[0][len(num):].isdigit()) and len(c) > 6:
            show(c); hit += 1
    if not hit: print(a, '없음')
