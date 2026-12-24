import asyncio,json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await br.new_context(**p.devices['iPhone 14 Pro']); pg=await ctx.new_page()
        errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        out={}
        for ch,cid in [(1,'nn-41-001-002a'),(9,'nn-41-009-049a'),(4,'nt-41-04-0231')]:
            await pg.goto(f'http://localhost:8765/books/index.html#/r/bib-40-{ch}'); await pg.wait_for_timeout(3500)
            el=pg.locator(f'[data-nt="{cid}"]:visible').first
            n=await pg.locator(f'[data-nt="{cid}"]').count()
            if n==0: out[cid]='표시 없음'; continue
            await el.scroll_into_view_if_needed(); await pg.wait_for_timeout(600)
            await pg.screenshot(path=f'/tmp/mk_{ch}_verse.png')
            await el.click(); await pg.wait_for_timeout(1800)
            await pg.screenshot(path=f'/tmp/mk_{ch}_card.png')
            txt=await pg.evaluate("()=>{const s=[...document.querySelectorAll('.sheet, .bs, [role=dialog]')].filter(e=>e.offsetHeight>0);return s.map(e=>e.innerText).join('\\n=====\\n')}")
            out[cid]=txt[:400]
            await pg.go_back(); await pg.wait_for_timeout(1200)
            out[cid+'_back']=pg.url
        print(json.dumps(out,ensure_ascii=False,indent=1)); print('errors',errs)
        await br.close()
asyncio.run(main())
