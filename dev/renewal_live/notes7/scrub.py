# 12-12 총괄: 독자가 읽는 카드에 남은 작업 말(요약 도구로 읽음, 이번 꾸러미, 우리 자료에 없어 등)을 빌드 때 걷어 낸다.
# - 출처(src) 칸: '요약 도구로 읽음/읽고 요약' → '요약해 읽음' (출처 표시는 남김)
# - 본문 칸: 괄호 '(요약 도구로 읽음…)'은 지우고, 자료가 있고 없음을 말하는 문장은 통째로 지움
import json, glob, re
META = re.compile(r'이번 꾸러미|꾸러미에 (없|이)|우리 자료에|이번 자료(에|에서)|요약 도구|검색 한도|원고 가운데 이 절|원고에도 없어요|원고에는 없어요|따로 읽지 못했|이번 묶음|memo 참고')   # 12-12 작업 메모 문장 더함
PAREN = re.compile(r'\s*\((요약 도구로 읽[^()]*|[^()]*요약 도구로 읽[^()]*)\)')
SENT = re.compile(r'[^.!?]*?[.!?](?=\s|$)|[^.!?]+$')
def fix_src(t):
    t = re.sub(r'요약 도구로 읽고 요약', '읽고 요약', t)
    t = re.sub(r'(웹 페이지를 |설교 페이지를 |설교 전문 페이지를 |자동 녹취록을 |본문을 )?요약 도구로 읽음', '요약해 읽음', t)
    t = re.sub(r'요약 도구로 읽', '요약해 읽', t)
    t = re.sub(r'요약 도구로 확인', '요약해 확인', t)
    t = re.sub(r'(웹 )?요약 도구(의|가 준|가)? ?', '요약 ', t).replace('요약 )', '요약)').replace('  ', ' ')
    t = re.sub(r'이번 꾸러미|이번 자료', '이번에 본 자료', t)
    t = t.replace('우리 앱 본문', '우리 본문').replace('앱 본문', '우리 본문').replace('우리 우리 본문', '우리 본문')
    t = re.sub(r'\(모음 본문 [^()]*\)', '', t)
    return t
def fix_txt(t):
    t2 = PAREN.sub('', t)
    t2 = re.sub(r'\s?\(요약\)', '', t2)
    t2 = t2.replace('우리 앱 본문', '우리 본문').replace('앱 본문', '우리 본문').replace('우리 우리 본문', '우리 본문')
    t2 = re.sub(r'\s?\(OSHB(\(WLC\))? 형태 분석\)', '', t2)
    t2 = re.sub(r'\s?\((OSHB|TBESH|STEPBible)[^()]{0,20}\)', '', t2)   # 12-12 자료 약칭 괄호
    t2 = re.sub(r'OSHB(\(WLC\))? ?(형태 )?분석(에서|으로|에 따르면)?', '형태 분석\\3', t2).replace('TBESH', '사전')
    t2 = t2.replace('에 걸린 기존 카드', '에 걸린 해설').replace('기존 카드', '다른 해설 카드')
    if META.search(t2):
        ss = [s for s in SENT.findall(t2) if s.strip()]
        keep = [s for s in ss if not META.search(s)]
        t2 = ''.join(keep).strip()
    return t2
def walk(o, in_src=False):
    n = 0
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k in ('memo', 'id', 'link'): continue
            if isinstance(v, str):
                nv = fix_src(v) if (in_src or k in ('src', 't') and in_src) else fix_txt(v)
                if nv != v: o[k] = nv; n += 1
            else: n += walk(v, in_src or k == 'src')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str):
                nv = fix_src(v) if in_src else fix_txt(v)
                if nv != v: o[i] = nv; n += 1
            else: n += walk(v, in_src)
        if not in_src:
            o[:] = [x for x in o if not (isinstance(x, str) and not x.strip())]
    return n
def run(app):
    tot = 0
    for p in sorted(glob.glob(f'{app}/bible/nt/*.json')):
        d = json.load(open(p)); n = 0
        for cid, c in d.items(): n += walk(c)
        if n: json.dump(d, open(p, 'w'), ensure_ascii=False, separators=(',', ':')); tot += n
    return tot
if __name__ == '__main__':
    import sys; print(run(sys.argv[1]))
