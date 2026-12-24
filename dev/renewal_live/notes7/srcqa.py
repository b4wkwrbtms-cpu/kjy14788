# 출처 검사 (12-24 사용자: "앞으로 위키 백과만 갖고 가져오는건 금지다", "당연히 펴봐야지")
import json, os, re
OK = re.compile(r'위키백과.{0,40}본문은 확인하지 못')   # 12-24 18:49 사용자: 중요한 내용은 이렇게 밝히면 써도 됨
R = '/home/claude/renewal/notes7/nt'
def check(fid):
    err = []
    for kind in ('new', 'src', 'srcadd', 'srcfix'):
        p = f'{R}/{kind}/{fid}.jsonl'
        for n, l in enumerate(open(p) if os.path.exists(p) else [], 1):
            if not l.strip(): continue
            r = json.loads(l); t = json.dumps(r.get('new') if kind == 'srcfix' else ((r.get('card') or {}).get('src') if kind == 'new' else r), ensure_ascii=False)
            if re.search(r'wikipedia|wikiwand|위키백과|나무위키', t, re.I) and not OK.search(t): err.append(f'{kind} {n}줄: 위키백과를 출처로 댐 — 원래 책·글을 직접 열어 그것을 출처로. 꼭 필요한데 못 열면 "위키백과에 정리된 내용이고, 책 본문은 확인하지 못했어요"를 밝혀요')
            if re.search(r'인용된 대목으로|정리된 내용으로|재인용', t) and not OK.search(t): err.append(f'{kind} {n}줄: 직접 펴 보지 않은 책을 출처로 댐')
    return err
