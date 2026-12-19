import json,sys
for i in sys.argv[1:]:
    d=json.load(open(f'/home/claude/renewal/notes3/out/sw-01-{i}.json'))
    print('=====',d['id'],d['term']); print('Q:',d['q']); print('CORE:',d['core'])
    for b in d.get('body',[]): print(' B:',b[:260])
    for x in d['deep']:
        print(' ##',x['h'])
        for p in x['p']: print('   -',p[:260])
