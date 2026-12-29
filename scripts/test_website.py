"""Real Chromium checks for the standalone static site; no public hosting."""
import functools
import http.server
import json
from pathlib import Path
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'reports/ci/website'
OUT.mkdir(parents=True, exist_ok=True)
FIXTURE = b'CHURN WEBSITE DOWNLOAD ROUTING TEST ONLY'
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    exe_available = True
    def log_message(self, *args): pass
    def executable(self, head=False):
        if not self.exe_available:
            self.send_error(404); return
        self.send_response(200)
        self.send_header('Content-Type','application/octet-stream')
        self.send_header('Content-Disposition','attachment; filename="ChurnStudio.exe"')
        self.send_header('Content-Length',str(len(FIXTURE)))
        self.end_headers()
        if not head: self.wfile.write(FIXTURE)
    def do_GET(self):
        if self.path=='/ChurnStudio.exe': self.executable()
        else: super().do_GET()
    def do_HEAD(self):
        if self.path=='/ChurnStudio.exe': self.executable(head=True)
        else: super().do_HEAD()
server = http.server.ThreadingHTTPServer(('127.0.0.1',0), functools.partial(QuietHandler,directory=str(ROOT/'website')))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
checks=[]
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        context=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True)
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        # A clearly marked fixture tests download wiring, not the Windows binary.
        fixture=FIXTURE
        page.goto(url)
        expect(page.get_by_role('heading',level=1)).to_contain_text('See the signal.')
        expect(page.locator('.hero-art')).to_be_visible()
        assert page.locator('#signal-canvas').evaluate('(c)=>c.width>0&&c.height>0')
        page.screenshot(path=str(OUT/'desktop.png'))
        checks.append('Desktop hero, 3D canvas and genuine assets render')
        hero = page.locator('.hero').bounding_box()
        page.mouse.move(hero['x'] + 100, hero['y'] + 180)
        page.wait_for_timeout(400)
        left_transform = page.locator('.scene').evaluate('(e)=>getComputedStyle(e).transform')
        page.mouse.move(hero['x'] + hero['width'] - 100, hero['y'] + 400)
        page.wait_for_timeout(400)
        assert left_transform != page.locator('.scene').evaluate('(e)=>getComputedStyle(e).transform')
        assert page.locator('.hero').evaluate('(e)=>e.classList.contains("has-pointer")')
        assert page.locator('.pointer-orb').evaluate('(e)=>getComputedStyle(e).opacity') == '1'
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        checks.append('Real mouse movement changes 3D hero orientation and cursor glow')
        for card in page.locator('[data-tilt]').all():
            card.scroll_into_view_if_needed()
            box = card.bounding_box()
            page.mouse.move(box['x'] + box['width'] * .75, box['y'] + box['height'] * .4)
            page.wait_for_timeout(350)
            assert card.evaluate('(e)=>parseFloat(e.style.getPropertyValue("--tilt-y"))') > 0
            page.mouse.move(5, 5)
            assert card.evaluate('(e)=>e.style.getPropertyValue("--tilt-y")') == ''
        expect(page.locator('.profile-name')).to_have_text('Gokul Vinayagam')
        assert page.locator('.creator-source').get_attribute('href') == 'https://github.com/Gokul-Vinayagam/churn-studio'
        page.locator('#creator').scroll_into_view_if_needed()
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT/'creator.png'))
        checks.append('All three 3D cards respond and reset; creator identity and source link')
        for i in range(7):
            button=page.locator(f'[data-module="{i}"]')
            button.click()
            expect(button).to_have_attribute('aria-pressed','true')
            expect(page.locator('#module-number')).to_have_text(f'{i+1:02}')
            assert page.locator('#module-points li').count()==3
        checks.append('All seven module explorer states')
        for index in range(2):
            with page.expect_download() as download:
                page.locator('[data-download]').nth(index).click()
            assert download.value.suggested_filename=='ChurnStudio.exe'
            assert Path(download.value.path()).read_bytes()==fixture
        checks.append('Both relative EXE download links (routing fixture, not EXE retest)')
        page.locator('.checksum summary').click()
        expect(page.locator('#checksum-value')).to_have_text('156540b1b237227703e2a795e4e44c00bc327ff24d9de3b49d0cbd20cf2527ce')
        context.grant_permissions(['clipboard-read','clipboard-write'])
        page.locator('#copy-checksum').click()
        expect(page.locator('#copy-status')).to_have_text('Checksum copied.')
        checksum_links = page.locator('a[href="ChurnStudio.exe.sha256"]')
        assert checksum_links.count() == 2
        for link in checksum_links.all():
            with page.expect_download() as dl: link.click()
            assert '156540b1b237227703e2a795e4e44c00bc327ff24d9de3b49d0cbd20cf2527ce' in Path(dl.value.path()).read_text()
        checks.append('Checksum copy and both optional checksum downloads')
        for item in page.locator('.faq-list details').all():
            item.locator('summary').click(); expect(item.locator('p')).to_be_visible()
        checks.append('All FAQ disclosures')
        for width in [1440,768,390,320]:
            page.set_viewport_size({'width':width,'height':844})
            page.evaluate("scrollTo({top:0,behavior:'instant'})")
            page.wait_for_timeout(300)
            if not page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'):
                page.screenshot(path=str(OUT/f'overflow-{width}.png'),full_page=True)
                print(page.evaluate("[...document.querySelectorAll('body *')].map(e=>({tag:e.tagName,cls:e.className,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,width:e.getBoundingClientRect().width})).filter(e=>e.right>innerWidth+1||e.left< -1)"),flush=True)
                raise AssertionError(f'Overflow at {width}')
            if width==390:
                page.screenshot(path=str(OUT/'mobile.png'))
                page.get_by_role('button',name='Open navigation',exact=True).click()
                expect(page.locator('#navigation')).to_be_visible()
                page.keyboard.press('Escape')
                expect(page.locator('.menu-toggle')).to_have_attribute('aria-expanded','false')
                expect(page.locator('.menu-toggle')).to_be_focused()
                page.get_by_role('button',name='Open navigation',exact=True).click()
                page.locator('#navigation').get_by_role('link',name='Features',exact=True).click()
                expect(page.locator('.menu-toggle')).to_have_attribute('aria-expanded','false')
        checks.append('1440/768/390/320px overflow checks and mobile navigation/keyboard escape')
        page.emulate_media(reduced_motion='reduce')
        expect(page.locator('html')).to_have_class('js motion-paused')
        page.set_viewport_size({'width':1440,'height':1000})
        page.evaluate("scrollTo({top:0,behavior:'instant'})")
        page.mouse.move(200, 300)
        assert not page.locator('.hero').evaluate('(e)=>e.classList.contains("has-pointer")')
        assert page.locator('.pointer-orb').evaluate('(e)=>getComputedStyle(e).display') == 'none'
        assert all(card.evaluate('(e)=>getComputedStyle(e).transform') == 'none' for card in page.locator('[data-tilt]').all())
        expect(page.locator('#motion-toggle')).to_have_attribute('aria-pressed','true')
        page.locator('#motion-toggle').click()
        expect(page.locator('#motion-toggle')).to_have_attribute('aria-pressed','false')
        page.locator('#motion-toggle').click()
        checks.append('Reduced motion and explicit animation pause/resume')
        touch=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        touchpage=touch.new_page(); touchpage.goto(url)
        touchpage.locator('.hero-copy h1').tap()
        assert touchpage.locator('.pointer-orb').evaluate('(e)=>getComputedStyle(e).display') == 'none'
        assert not touchpage.locator('.hero').evaluate('(e)=>e.classList.contains("has-pointer")')
        assert touchpage.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        touch.close()
        checks.append('Touch viewport excludes hover effects and retains natural layout')
        for link in page.locator('a[href^="#"]').all():
            target=link.get_attribute('href')
            if target!='#': assert page.locator(target).count()==1, target
        assert page.locator('img').evaluate_all('(imgs)=>imgs.every(i=>i.complete&&i.naturalWidth>0)')
        checks.append('Internal anchors and image assets')
        page.set_viewport_size({'width':1440,'height':1000})
        for reveal in page.locator('.reveal').all():
            reveal.scroll_into_view_if_needed()
        page.evaluate("scrollTo({top:0,behavior:'instant'})")
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT/'full-site.png'),full_page=True)
        assert not errors, errors
        QuietHandler.exe_available = False
        missing=browser.new_page()
        missing.goto(url)
        expect(missing.locator('[data-availability]').first).to_be_visible()
        checks.append('Helpful message when publisher has not supplied EXE')
        nojs=browser.new_context(java_script_enabled=False)
        static=nojs.new_page();static.goto(url)
        expect(static.get_by_role('heading',level=1)).to_be_visible()
        assert static.locator('[data-download]').first.get_attribute('href')=='ChurnStudio.exe'
        checks.append('No-JavaScript content and download link remain available')
        browser.close()
    (OUT/'result.json').write_text(json.dumps({'status':'passed','checks':checks,'page_errors':errors,'scope':'Static website only; EXE separately verified in Windows workflow. No hosted deployment performed.'},indent=2))
    print(json.dumps({'status':'passed','checks':len(checks),'page_errors':errors}))
finally:
    server.shutdown();server.server_close()
