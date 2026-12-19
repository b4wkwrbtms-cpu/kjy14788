#!/bin/bash
# 작업 폴더 핵심(기준·카드·점검표·고침표·도구)을 한 파일로 묶는다. 비공개 폴더(/home/claude/private)는 넣지 않는다.
# 쓰기: bash notes7/backup.sh  → /mnt/user-data/outputs/renewal_core_MMDD.tgz (25MB 이하여야 사용자 컴퓨터로 보낼 수 있음)
# 그다음 총괄이 device_commit_files 로 C:\Users\user\Documents\성경리뉴얼_백업\ 에 보낸다. 권이 끝날 때마다 한 번.
cd /home/claude && mkdir -p /mnt/user-data/outputs && F=/mnt/user-data/outputs/renewal_core_$(date +%m%d).tgz
tar -h --exclude='__pycache__' --exclude='renewal/notes7/pk' --exclude='renewal/notes7/work' --exclude='renewal/notes5/pk' --exclude='renewal/notes5/work' --exclude='renewal/notes2/in' --exclude='renewal/notes2/work' --exclude='*.png' -czf "$F" renewal/notes7 renewal/notes5 renewal/notes3 renewal/notes2 renewal/tools renewal/rev4/out 2>/dev/null
ls -la "$F"
