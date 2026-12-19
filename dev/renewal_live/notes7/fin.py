# 묶음 마무리: python3 notes7/fin.py <bid> "한 줄 요약"  → qa7 오류 0이면 done.json 에 넣고 REPORTS 에 한 줄
import sys, json, subprocess
R = '/home/claude/renewal/notes7'; bid = sys.argv[1]; msg = sys.argv[2] if len(sys.argv) > 2 else ''
out = subprocess.run(['python3', f'{R}/qa7.py', bid], capture_output=True, text=True).stdout.strip().split('\n')
print(out[-2][:200] if len(out) > 1 else '', '|', out[-1])
if out[-1].strip() == '오류 0':
    d = json.load(open(f'{R}/done.json'))
    if bid not in d: d.append(bid); json.dump(d, open(f'{R}/done.json', 'w'))
    open(f'{R}/REPORTS.md', 'a').write(f'\n- {bid}: {out[-2] if len(out) > 1 else ""} {msg}\n')
