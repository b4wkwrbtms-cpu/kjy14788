# 작업 폴더 되살리기 (12-19 만듦)
서버가 바뀌어 /home/claude/renewal 이 사라졌을 때:
1. 저장소: git clone https://github.com/b4wkwrbtms-cpu/kjy14788 /home/claude/kjy14788
2. 작업 폴더: cd /home/claude/kjy14788 && git worktree add -f /home/claude/wip origin/v30-wip && cp -a /home/claude/wip/dev/renewal_live /home/claude/renewal
3. 빌드 바탕(57n 배포본): mkdir -p /home/claude/renewal/base57n && cd /home/claude/kjy14788 && git archive e7fdc0b bible | tar x -C /home/claude/renewal/base57n
4. 원어 자료: mkdir -p /home/claude/data_src && cd /home/claude/data_src && git clone --depth 1 https://github.com/openscriptures/morphhb && git clone --depth 1 https://github.com/morphgnt/sblgnt && git clone --depth 1 https://github.com/STEPBible/STEPBible-Data
   python3 /home/claude/renewal/tools/build_orig.py ; mkdir -p /home/claude/bw/lex && cp /home/claude/renewal/tools/lex.py /home/claude/bw/lex/
5. ln -sfn /home/claude /home/claude/b4wkwrbtms-cpu
6. app: cp -r /home/claude/kjy14788/bible /home/claude/renewal/app/bible  (또는 python3 tools/overlay.py)
7. 확인: OVERLAY_OUT=/tmp/chk python3 tools/overlay.py --check → 배포본과 같아야 함
빌드는 tools/overlay.py, 배포는 tools/deploy2.sh VER "설명". 옛 mkapp.py 는 입력 일부가 사라져 쓰지 않음.
