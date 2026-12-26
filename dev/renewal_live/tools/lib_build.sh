#!/bin/bash
# 서재(로컬 주석·사전) 다시 받기. 자료: kyle-orth/bible-study-commentary 의 GitHub 릴리스(data-1), 공개 저작물·CC 자료.
set -e; mkdir -p /home/claude/lib/dl /home/claude/lib/cm; cd /home/claude/lib/dl
for p in abbott adam-clarke barnes burkitt catena dtn jamieson-fausset-brown john-calvin john-gill keil-delitzsch lightfoot luther matthew-henry pnt scofield tfg tyndale core original; do
  [ -s $p.zip ] || curl -sL -m 180 -o $p.zip https://github.com/kyle-orth/bible-study-commentary/releases/download/data-1/$p.zip
done
cd ../cm; for z in ../dl/*.zip; do unzip -qo $z; done; du -sh .
