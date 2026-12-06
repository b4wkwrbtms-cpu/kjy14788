#!/bin/bash
# 성경 자료 빌드 → 곽준영키우기(main)·유엘이키우기 배포. 사용: deploy_bible.sh 새X_VER "커밋 설명"
set -e
VER="$1"; MSG="$2"
cd /home/claude/renewal && python3 tools/mkapp.py 2>&1 | grep -E "3차|옛 밑줄|다른 책|Traceback|Error" 
cd /home/claude/kjy14788 && git pull -q origin main
for d in mz nt x he smt; do cp -r /home/claude/renewal/app/bible/$d/. bible/$d/; done; cp /home/claude/renewal/app/bible/*.json bible/
sed -i "s/sbk-bib-[0-9a-z]*/sbk-bib-$VER/" books/sw.js; S=$(grep -o 'sbk-app-[0-9]*' books/sw.js | head -1 | sed 's/sbk-app-//'); sed -i "s/sbk-app-$S/sbk-app-$((S+1))/" books/sw.js
git add -A && git commit -qm "$VER: $MSG

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01F8jn36rJ2Yy86BxJJDZ5Eb" && git push -q origin main && git log --oneline -1 | cut -c1-60
# 12-07 사용자: 곽준영키우기·유엘이키우기에는 이제 넣지 않는다(서가만). 유엘이키우기 배포와 곽준영키우기 X_VER·sw 올리기를 뺌.
cd /home/claude/wip && git add -A dev && git commit -qm "$VER 배포본: $MSG

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01F8jn36rJ2Yy86BxJJDZ5Eb" && git push -q origin v30-wip && echo wip-saved
