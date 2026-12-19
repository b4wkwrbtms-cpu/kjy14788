# 신약 한 장 한 번에(ntw) 꾸러미: 층 전부(rpk) + 해설 보강(kpk)을 같은 묶음 id 로. 쓰기: python3 notes7/ntwpk.py 41 1 [41 2 ...]
import sys
sys.path.insert(0, '/home/claude/renewal/notes7')
sys.argv_save = sys.argv[:]; sys.argv = [sys.argv[0]]
import ntpk, ntkpk
a = sys.argv_save[1:]
for i in range(0, len(a), 2):
    b, c = int(a[i]), int(a[i + 1]); fid = f'ntw{b}{c:03d}'
    ntpk.rpk(fid, [(b, c)]); ntkpk.kpk(b, c, fid)
