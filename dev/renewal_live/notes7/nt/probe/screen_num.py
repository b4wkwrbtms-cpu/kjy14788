# 민수기 36장을 아이폰 14 Pro 화면으로 열어 밑줄을 모두 눌러 보는 시험: python3 screen_num.py 주소 [책번호 bib] [장…]
import asyncio,json,sys
from playwright.async_api import async_playwright
base=sys.argv[1]; chs=[int(x) for x in sys.argv[2:]] or list(range(1,37))
async def one(br,p,ch,sem,res):
    async with sem:
        ctx=await br.new_context(**p.devices['iPhone 14 Pro'],service_workers='block',ignore_https_errors=True); pg=await ctx.new_page()
        errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)[:120]))
        try:
            await pg.goto(f'{base}#/r/bib-3-{ch}',timeout=90000); await pg.wait_for_selector('[data-nt]',state='attached',timeout=60000); await pg.wait_for_timeout(1500)
            r=await pg.evaluate('''async()=>{const sl=ms=>new Promise(r=>setTimeout(r,ms));
              const E=[...document.querySelectorAll('[data-nt]')].filter(e=>e.offsetParent); let ok=0,bad=[],und=[];
              for(const e of E){ e.click(); let t='',s=null;
                for(let i=0;i<40;i++){await sl(50); s=[...document.querySelectorAll('.sheet,.bs,[role=dialog]')].filter(x=>x.offsetHeight>0).pop(); t=s?s.innerText:''; if(t.length>60&&!/불러오는 중/.test(t))break;}
                if(t.length>60) ok++; else bad.push(e.dataset.nt+'|'+e.innerText.slice(0,20)+'|'+t.slice(0,40)); if(/undefined|NaN|\\[object/.test(t)) und.push(e.dataset.nt);
                history.back(); await sl(120);} 
              return {n:E.length,ok,bad,und,sw:document.documentElement.scrollWidth-innerWidth}}''')
            r['err']=errs
        except Exception as x: r={'fail':str(x)[:200],'err':errs}
        res[ch]=r; await ctx.close()
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); sem=asyncio.Semaphore(6); res={}
        await asyncio.gather(*[one(br,p,c,sem,res) for c in chs]); await br.close()
        print('장',len(res),'밑줄',sum(r.get('n',0) for r in res.values()),'열림',sum(r.get('ok',0) for r in res.values()))
        for c in sorted(res):
            r=res[c]
            if r.get('fail') or r['bad'] or r['und'] or r['err'] or r['sw']>0: print(c,json.dumps(r,ensure_ascii=False)[:500])
asyncio.run(main())
