#!/bin/bash
# 12-19: 작업 폴더가 서버 교체로 지워진 일 뒤로, 작업 폴더 전체(빌드 바탕 포함)를 저장소 v30-wip 가지의 dev/renewal_live 에 올려 둔다.
set -e
cd /home/claude/wip && git pull -q origin v30-wip 2>/dev/null || true
mkdir -p dev/renewal_live
rm -rf dev/renewal_live && mkdir -p dev/renewal_live && (cd /home/claude/renewal && tar cf - --exclude=./app --exclude=./app.build --exclude=./app.old --exclude=__pycache__ --exclude=./notes7/ff/pk --exclude=./base57n .) | tar xf - -C dev/renewal_live
git add -A dev/renewal_live && git commit -qm "작업 폴더 저장 ${1:-}

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01F8jn36rJ2Yy86BxJJDZ5Eb" && git push -q origin HEAD:v30-wip && echo "작업 폴더 저장 끝"
