#!/bin/bash
# 시험 빌드 + 점검(민수기 36장). 빌드가 실패하면 멈추고 /tmp/ovT 는 그대로 둠
cd /home/claude/renewal; sed 's#done.json#done_test.json#' tools/overlay.py > tools/_ov_test.py
rm -rf /tmp/ovB; if ! OVERLAY_OUT=/tmp/ovB python3 tools/_ov_test.py > /tmp/ovB.log 2>&1; then tail -5 /tmp/ovB.log; echo "빌드 실패"; exit 1; fi
mkdir -p /tmp/ovT/bible; cp -r /tmp/ovB/bible/. /tmp/ovT/bible/; cp /tmp/ovB.log /tmp/ovT.log
grep -o "('[a-z0-9]*', 'ntx04003[^)]*)" /tmp/ovB.log | head; grep "못 붙임\|못 찾음" /tmp/ovB.log | grep -v "보강 못" | cut -c1-600
python3 tools/chk_old.py $(seq -s, 1 36) ac 04 | grep -v "^  ('cfix'" | grep -v "없는 밑줄 \[\] 없는 풀이 \[\] 작업 말 {\('biblehub': [0-9]*\)\?[, ]*\('BibleHub': [0-9]*\)\?} 머리 True" | head -40
python3 tools/dupchk.py /tmp/ovT/bible 04; python3 tools/kpchk.py /tmp/ovT/bible 04; cd notes7; python3 gramchk.py /tmp/ovT/bible $(for i in $(seq 1 36); do echo 4 $i; done) | grep -v "곳 0" | head -20; python3 namechk.py /tmp/ovT/bible 4 all | tail -1
