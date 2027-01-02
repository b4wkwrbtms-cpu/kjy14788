import json,os,re,collections,sys
G='/home/claude/yoni871/gnosis'; L='/home/claude/lib/cm'
OSIS="Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev".split()
EN="genesis exodus leviticus numbers deuteronomy joshua judges ruth 1-samuel 2-samuel 1-kings 2-kings 1-chronicles 2-chronicles ezra nehemiah esther job psalms proverbs ecclesiastes song-of-solomon isaiah jeremiah lamentations ezekiel daniel hosea joel amos obadiah jonah micah nahum habakkuk zephaniah haggai zechariah malachi matthew mark luke john acts romans 1-corinthians 2-corinthians galatians ephesians philippians colossians 1-thessalonians 2-thessalonians 1-timothy 2-timothy titus philemon hebrews james 1-peter 2-peter 1-john 2-john 3-john jude revelation".split()
for src,dst in (('ellicott','ellicott'),('benson','benson'),('pulpit','pulpit'),('poole','poole'),('wesley','wesley'),('barnes','barnes-ot'),('expositor','expositor')):
    nb=ne=0; miss=[]
    for o,e in zip(OSIS,EN):
        if dst=='barnes-ot' and OSIS.index(o)>=39: continue
        f=f'{G}/{src}-restructured/{e}.json'
        if not os.path.exists(f): miss.append(o); continue
        d=json.load(open(f)); by=collections.defaultdict(list)
        for r in d['entries']:
            t=(r.get('content') or '').strip()
            if not t: continue
            a,b=int(r['start_chapter']),int(r['start_verse'] or 0); c,v=int(r.get('end_chapter') or a),int(r.get('end_verse') or b)
            by[a].append({'c1':a,'v1':b,'c2':c,'v2':v,'text':t}); ne+=1
        os.makedirs(f'{L}/{dst}/{o}',exist_ok=True); nb+=1
        for c,es in by.items(): json.dump({'entries':es},open(f'{L}/{dst}/{o}/{c}.json','w'),ensure_ascii=False)
    print(dst,'책',nb,'글',ne,'없는 책',miss[:8])
