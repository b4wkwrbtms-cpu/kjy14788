import json,sys
def V(b,c,v):
    d=json.load(open(f'/home/claude/renewal/app/bible/mz/{b:02d}.json'))
    return d[c-1]['v'][v-1].replace('\n',' ')
if __name__=='__main__':
    for a in sys.argv[1:]:
        b,cv=a.split(':',1); c,v=cv.split('.')
        if '-' in v:
            s,e=map(int,v.split('-'))
            print(a,' / '.join(V(int(b),int(c),x) for x in range(s,e+1)))
        else: print(a,V(int(b),int(c),int(v)))
