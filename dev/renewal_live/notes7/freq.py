# 쓰기: python3 notes7/freq.py <책번호> <장>  → 그 장에서 세 번 이상 되풀이되는 원어 기본형과 나오는 절 (K13·번역 불일치 찾기용)
import sys, collections
sys.path.insert(0, '/home/claude/renewal/tools'); import rev_chunks as rc
b, c = int(sys.argv[1]), int(sys.argv[2]); ch = rc.ochap(b, c)
cnt = collections.defaultdict(list); form = {}
STOP = {'853', '834', '3588', '5921', '413', '4480', '3605', '1961', '559', '3808', '2063', '2088', '1931', '859', '589', 'ὁ', 'καί', 'αὐτός', 'δέ', 'ἐν', 'εἰμί', 'εἰς', 'οὐ', 'ὅς', 'οὗτος', 'λέγω', 'ἐγώ', 'σύ', 'ὅτι', 'ἐκ', 'ἐπί', 'πρός', 'γάρ', 'μή', 'τις', 'διά', 'ἀπό', 'ἀλλά', 'πᾶς', 'ἵνα', 'τίς', 'ὡς', 'κατά', 'μετά', 'ἤ', 'οὖν', 'τε', 'εἰ', 'ἔχω', 'γίνομαι'}
it = ch.items() if isinstance(ch, dict) else enumerate(ch, 1)
for v, ws in it:
    for w in ws or []:
        lem = str(w[1]).split('/')[-1].strip().split(' ')[0] if b <= 39 else str(w[1])
        if not lem or lem in STOP or len(lem) < 2: continue
        cnt[lem].append(int(v)); form.setdefault(lem, w[0])
for lem, vs in sorted(cnt.items(), key=lambda x: -len(x[1])):
    if len(vs) < 3: break
    print(f'{len(vs):3d}회  {lem:8s} {form[lem]}  절: {sorted(set(vs))}')
