import json,sys
for i in sys.argv[1:]:
    d=json.load(open(f'/home/claude/renewal/notes3/out/sw-01-{i}.json'))
    print('=====',d['id'],d['term']); print('CORE:',d['core'][:300])
    print(' H:',' / '.join(x['h'] for x in d['deep']))
