import json,os,collections
src=open('/home/claude/work_conv/conv.py').read(); exec(src.split('for src,dst')[0])
W=(('geneva','geneva'),('maclaren','maclaren'),('haydock','haydock'),('bullinger','bullinger'),('chrysostom','chrysostom'),('augustine','augustine'),('meyer','meyer'),('bengel','bengel'),('vincent','vincent'),('burkitt','burkitt2'),('tyndale','tyndale2'),('jfb','jfb2'),('clarke','clarke2'),('calvin','calvin2'),('matthew-henry','henry2'),('gill','gill2'),('spurgeon','tod'),('dtn','dtn2'),('barnes','barnes2'))
OLD={'burkitt2':'burkitt','tyndale2':'tyndale','jfb2':'jamieson-fausset-brown','clarke2':'adam-clarke','calvin2':'john-calvin','henry2':'matthew-henry','gill2':'john-gill','dtn2':'dtn','barnes2':'barnes'}
for s,w in W:
    nb=ne=nc=0
    for o,e in zip(OSIS,EN):
        f=f'{G}/{s}-restructured/{e}.json'
        if not os.path.exists(f): continue
        d=json.load(open(f)); by=collections.defaultdict(list)
        for r in d['entries']:
            t=(r.get('content') or '').strip()
            if not t: continue
            a=int(r.get('start_chapter') or 0); b=int(r.get('start_verse') or 0)
            by[a].append({'c1':a,'v1':b,'c2':int(r.get('end_chapter') or a),'v2':int(r.get('end_verse') or b),'text':t})
        k=0
        for c,es in by.items():
            if w in OLD:   # 이미 있는 작품은 빠졌거나 20% 넘게 짧은 장만 채운다
                p=f'{L}/{OLD[w]}/{o}/{c}.json'; old=sum(len(x['text']) for x in json.load(open(p))['entries']) if os.path.exists(p) else 0
                if old>=0.8*sum(len(x['text']) for x in es): continue
            os.makedirs(f'{L}/{w}/{o}',exist_ok=True); json.dump({'entries':es},open(f'{L}/{w}/{o}/{c}.json','w'),ensure_ascii=False); k+=1; ne+=len(es)
        nc+=k; nb+=k>0
    print(w,'책',nb,'장',nc,'글',ne)
