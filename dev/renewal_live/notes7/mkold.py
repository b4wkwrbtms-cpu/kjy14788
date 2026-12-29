# 옛 책 단계별 지시문을 만든다(12-29). 모든 지시문에 OLDCOMMON.md 를 읽게 넣는다.
import re
B='/home/claude/renewal/notes7'
RD=f'\n\n## 먼저 읽을 공통 규칙\n- **{B}/OLDCOMMON.md 를 처음부터 끝까지 읽고 모두 지켜요.** 창세기·출애굽기에서 되풀이된 틀림을 모은 것이에요. 위 글과 다르면 공통 규칙이 이겨요. 사용자 지시: “확실하게 해. 두 번 안 하게.”\n'
def fill(T,d):
    for k,v in d.items(): T=T.replace('{'+k+'}',str(v))
    T=T.replace('/home/claude/renewal/app/bible/mz/BB.json','/tmp/ovT/bible/mz/BB.json').replace('/tmp/ovT/bible/mz/01.json','/tmp/ovT/bible/mz/BB.json')
    left=re.findall(r'\{[A-Z0-9]+\}',T); assert not left,left
    return T
