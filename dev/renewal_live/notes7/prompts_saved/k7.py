import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(**p.devices['iPhone 14 Pro'],service_workers='block'); pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        for ch,word,term in [(15,'주님의 백성이 지나갈 때까지','누가 있어요')]:
            await pg.goto(f'http://localhost:8765/books/#/r/bib-1-{ch}'); await pg.wait_for_timeout(2500)
            n=await pg.evaluate("document.querySelectorAll('.r-col a.nl').length"); has=await pg.evaluate(f"document.querySelector('.r-col').innerText.includes('{word}')")
            els=await pg.query_selector_all(f"a.nl:has-text('{term}')"); txt=''
            if els:
                el=els[0]; lab=(await el.inner_text())[:20]
                await el.scroll_into_view_if_needed(); await el.click(); await pg.wait_for_timeout(1200)
                txt=lab+' ⇒ '+(await pg.evaluate("document.body.innerText")).split('닫기')[-1][:200].replace('\n',' / ')
                await pg.screenshot(path=f'/tmp/k7_{ch}.png')
            print(ch,'밑줄',n,'본문',has,'|',term,'→',txt)
        print('오류',errs[:2]); await b.close()
asyncio.run(main())
