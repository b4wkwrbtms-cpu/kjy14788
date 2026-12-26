# 카드에서 '남의 말을 이름 붙여 옮긴 문장'을 기계로 뽑는다(근거 장부의 칸을 미리 만든다).
import re
NAMES = ['카일·델리취', '카일', '델리취', '틴데일', 'JFB', '클라크', '라이트풋', '버킷', '황금 사슬', '칼뱅', '루터', '웨슬리', '스펄전', '켈러', '로이드존스', '매튜 헨리', '헨리', '아우구스티누스', '크리소스토모스', '크리소스토무스', '아퀴나스',
         '마이어', '벵겔', '반스', '엘리콧', '풀핏', '강단 주석', '케임브리지', '엑스포지터스', '빈센트', '제이미슨', 'JFB', '벤슨', '클라크', '매튜 풀',
         '제네바', '알포드', '매클래런', '오리게네스', '히에로니무스', '이레네우스', '테르툴리아누스', '유세비우스', '요세푸스', '필론', '미쉬나', '탈무드', '타르굼',
         '미드라시', '라시', '애벗스미스', '세이어', 'Thayer', 'BDAG', '메츠거', '스크리브너', '장진명', '유기성', 'IVP', '성경신학사전', '교리서', '소교리문답',
         '예레미아스', '슈바이처', '본회퍼', '카슨', '프랜스', '키너', '헤이스팅스', '트렌치', 'ICC', '국제비평주석', '칠십인역 사전']
CLAIM = re.compile(r'읽어요|봐요|말해요|풀어요|풀이해요|설명해요|적어요|덧붙여요|해석해요|짚어요|이어요|들어요|밝혀요|주장해요|반박|보았어요|읽었어요|불러요|옮겨요|따르면|주석|설교|사전')
# 한 글자·흔한 말과 겹치는 이름(길 Gill, 풀 Poole, 혼 Horne, 라시)은 이름 꼴 + (옮기는 말이 있거나 다른 이름이 함께 있을 때)만
SHORT = {'길': re.compile(r'(?<![가-힣])길(?:은|도|과|와|의|,|·|\()'), '풀': re.compile(r'(?<![가-힣])풀(?:은|도|과|와|의|,|·|\()'),
         '혼': re.compile(r'(?<![가-힣])혼(?:은|도|의|\()'), '라시': re.compile(r'(?<![가-힣])라시(?:는|도|의|,|·|\()')}
PAT = re.compile('|'.join(('(?<!나)' if n == '루터' else '') + re.escape(n) for n in NAMES if n != '라시'))   # 12-27: ‘나루터’가 루터로 잡힘
SPLIT = re.compile(r'(?<=[.?!])["”’)]?\s+')

def sentences(p):
    out, i = [], 0
    for m in SPLIT.finditer(p):
        if re.search(r'(?:\bNo|\bSt|\bDr|\bvol|\bVol|\bcf|\bpp?|\b[A-Z])\.["”’)]?\s+$', p[i:m.end()]): continue   # 'No. 460', 'E. B.' 같은 줄임말 뒤에서는 끊지 않음
        out.append(p[i:m.end()].strip()); i = m.end()
    if p[i:].strip(): out.append(p[i:].strip())
    return out

def named(card):
    """카드에서 이름 붙은 문장 [(구획, 소제목, 문장, [이름])]"""
    rows = []
    for sec in card.get('bl') or []:
        for it in sec.get('it') or []:
            for p in it.get('p') or []:
                for s in sentences(p):
                    ns = set(m.group(0) for m in PAT.finditer(s))
                    for nm, rx in SHORT.items():
                        if rx.search(s) and (ns or CLAIM.search(s)): ns.add(nm)
                    if '헨리' in ns and '매튜 헨리' in ns: ns.discard('헨리')
                    if ns: rows.append((sec.get('s'), it.get('h') or '', s, sorted(ns)))
    return rows
