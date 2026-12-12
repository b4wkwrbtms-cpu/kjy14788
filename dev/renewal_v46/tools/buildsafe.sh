#!/bin/bash
# 12-12: 작업자가 app/ 을 읽는 동안에도 안전하게 빌드한다. app 사본(app.build)에서 지은 뒤 이름만 바꿔 끼운다.
set -e
cd /home/claude/renewal
rm -rf app.build app.old
cp -a app app.build
MKAPP_OUT=/home/claude/renewal/app.build python3 tools/mkapp.py "$@"
mv app app.old && mv app.build app && rm -rf app.old
echo "buildsafe: 바꿔 끼움 끝"
