# 좁힌 검증 꾸러미. python3 narrowv.py ntv11002a [...] → 같은 파일의 '볼 것'을 네 갈래로 거르고, 원래 것은 nt/onev/full/ 에 둠
# 남기는 것: 주석가 이름(이름), 문법 꼴(꼴), 횟수·처음·유일(일반화), 다른 책 장절(장절 가운데 맡은 책이 아닌 책을 대는 문장)
import json, re, sys, os, shutil
N = '/home/claude/renewal/notes7'
BK = '창세기 출애굽기 레위기 민수기 신명기 여호수아 사사기 룻기 사무엘상 사무엘하 열왕기상 열왕기하 역대상 역대하 에스라 느헤미야 에스더 욥기 시편 잠언 전도서 아가 이사야 예레미야 예레미야애가 에스겔 다니엘 호세아 요엘 아모스 오바댜 요나 미가 나훔 하박국 스바냐 학개 스가랴 말라기 마태복음 마가복음 누가복음 요한복음 사도행전 로마서 고린도전서 고린도후서 갈라디아서 에베소서 빌립보서 골로새서 데살로니가전서 데살로니가후서 디모데전서 디모데후서 디도서 빌레몬서 히브리서 야고보서 베드로전서 베드로후서 요한일서 요한이서 요한삼서 유다서 요한계시록 창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계'.split()
PAT = re.compile('(' + '|'.join(sorted(BK, key=len, reverse=True)) + r')\s?\d+(?::\d+|편|장)')
CNT = re.compile(r'(한|두|세|네|다섯|여섯|일곱|여덟|아홉|열[가-힣]{0,2}|스무|스물[가-힣]{0,2}|서른|마흔|쉰|\d+)\s?(번|곳|차례|군데)|처음|유일|뿐이')
def keep(it, own):
    g = it['갈래']
    if CNT.search(it['문장']): return True
    if any(k in g for k in ('이름', '꼴', '일반화')): return True
    if '장절' in g: return any(m not in own for m in PAT.findall(it['문장']))
    return False
if __name__ == '__main__':
    os.makedirs(f'{N}/nt/onev/full', exist_ok=True)
    names = json.load(open('/home/claude/renewal/app/bible/xbooks.json')) if False else None
    for vid in sys.argv[1:]:
        p = f'{N}/nt/onev/{vid}.json'; shutil.copy(p, f'{N}/nt/onev/full/{vid}.json')
        pk = json.load(open(p)); b = pk['b']; own = {BK[b - 1], BK[66 + b - 1]}
        a = pk['볼 것']; pk['볼 것'] = [it for it in a if keep(it, own)]; pk['좁힌 검증'] = '볼 것을 주석 인용·문법 꼴·횟수/처음/유일·다른 책 장절 네 갈래로 미리 걸렀어요.'
        json.dump(pk, open(p, 'w'), ensure_ascii=False)
        print(vid, '볼 것', len(a), '→', len(pk['볼 것']), os.path.getsize(p), '바이트')
