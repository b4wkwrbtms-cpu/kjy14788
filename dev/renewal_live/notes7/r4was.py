# 사용: python3 notes7/r4was.py 5:1:21 5:2:7 ...  → rev4 단계(4차 검토 반영 직후) 본문을 /tmp/r4was.json 에 씀
# rev4/out 고침의 was 는 이 시점 본문이어야 해요(뒤 단계 subfix·괄호 풀이가 본문을 또 바꿔요).
import sys, os, json, subprocess
R0 = '/home/claude/renewal'
keys = [tuple(int(x) for x in a.split(':')) for a in sys.argv[1:]]
s = open(f'{R0}/tools/mkapp.py').read()
k = "print('4차 원어 결 검토 반영'"
i = s.index(k); j = s.index('\n', i)
dump = ("\n_K=" + repr(keys) + "\n_O={}\nfor (_b,_c,_v) in _K:\n    _O[f'{_b}:{_c}:{_v}']=json.load(open(f'{B46}/{_b:02d}/{_c:03d}.json'))['v'][_v-1]\n"
        "json.dump(_O,open('/tmp/r4was.json','w'),ensure_ascii=False,indent=1); import sys as _s; _s.exit(0)\n")
open('/tmp/mk_r4was.py', 'w').write(s[:j+1] + dump + s[j+1:])
env = dict(os.environ, MKAPP_OUT='/tmp/app_r4was')
subprocess.run(['python3', '/tmp/mk_r4was.py'], cwd=R0, env=env, stdout=subprocess.DEVNULL)
print(open('/tmp/r4was.json').read())
