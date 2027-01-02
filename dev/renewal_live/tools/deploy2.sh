#!/bin/bash
# 12-19 복구판 배포: 57n 배포본 위에 덧입혀(tools/overlay.py) 서가에만 배포. 사용: deploy2.sh 새VER "커밋 설명"
set -e
VER="$1"; MSG="$2"
cd /home/claude/renewal
rm -rf app.build app.old; mkdir -p app.build
OVERLAY_OUT=/home/claude/renewal/app.build python3 tools/overlay.py
[ -d app ] && mv app app.old; mv app.build app; rm -rf app.old
# 2027-01-02: 민수기부터 문법 이름이 사라지면 배포를 멈춤(옛 방식으로 끝난 책은 뺌)
CHS=$(python3 -c "
import json,re
d=json.load(open('notes7/ff/done.json'))
print(' '.join(f'{int(m[1])} {int(m[2])}' for x in d for m in [re.fullmatch(r'ntv(\d\d)(\d{3})c',x)] if m and int(m[1]) not in (1,2,3,10,11,12,40,41,42)))")
if [ -n "$CHS" ]; then python3 notes7/gramchk.py app/bible $CHS || { echo "!! 문법 이름이 사라진 곳이 있어 배포하지 않음"; exit 1; }; fi
cd /home/claude/kjy14788 && git pull -q origin main
for d in mz nt x he smt; do cp -r /home/claude/renewal/app/bible/$d/. bible/$d/; done; cp /home/claude/renewal/app/bible/*.json bible/
sed -i "s/sbk-bib-[0-9a-z]*/sbk-bib-$VER/" books/sw.js; S=$(grep -o 'sbk-app-[0-9]*' books/sw.js | head -1 | sed 's/sbk-app-//'); sed -i "s/sbk-app-$S/sbk-app-$((S+1))/" books/sw.js
git add -A bible books/sw.js && git commit -qm "$VER: $MSG

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01F8jn36rJ2Yy86BxJJDZ5Eb" && git push -q origin main && git log --oneline -1 | cut -c1-70
python3 /home/claude/renewal/notes7/bridge.py /home/claude/renewal/app/bible > /home/claude/renewal/notes7/nt/bridge/_last.log 2>&1 && echo "구약↔신약 색인 다시 만듦" || echo "!! 구약↔신약 색인 만들기 실패"
bash /home/claude/renewal/tools/savework.sh "$VER"
