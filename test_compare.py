"""Verify local comparison, safe rendering, undo, and mobile layouts."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    for width in [390,1280]:
        page=browser.new_page(viewport={'width':width,'height':940})
        errors=[]
        page.on('pageerror',lambda error: errors.append(error))
        page.goto(Path('index.html').resolve().as_uri())
        page.set_default_timeout(3000)
        page.click('#example')
        old=page.input_value('#draft')
        page.click('#run')
        revised=page.input_value('#after')
        assert revised != old and page.input_value('#draft') == old
        assert page.locator('.editRow').count()==3
        page.click('#apply')
        assert page.input_value('#draft')==revised
        page.click('#compare')
        assert page.text_content('#before')==old
        assert page.text_content('#revised')==revised
        assert page.locator('#before del').count()>0
        assert page.locator('#revised ins').count()>0
        assert page.evaluate('document.getElementById("review").scrollWidth<=document.getElementById("review").clientWidth')
        if os.getenv('CAPTURE'):
            page.locator('#review').screenshot(path=f'/tmp/compare{width}.png')
        page.click('[data-view=inlineDiff]')
        assert page.locator('#inlineDiff del').count()>0 and page.locator('#inlineDiff ins').count()>0
        page.click('[data-view=editList]')
        page.locator('.editRow button').last.click()
        partial=page.input_value('#after')
        assert partial!=revised and partial!=old
        page.click('#apply')
        assert page.input_value('#draft')==partial
        page.click('#undo')
        assert page.input_value('#draft')==revised
        page.fill('#draft','')
        original='العلم مفيد.\n\nA <test> has 3 parts.'
        new='العلم مهم!\nA <img src=x> has 4 parts.'
        page.fill('#draft',original)
        page.click('#compare')
        expect(page.locator('#differenceCount')).to_have_text('No differences')
        assert not page.is_visible('#diffContent') and page.is_visible('#after')
        page.fill('#after',new)
        page.wait_for_function("document.querySelector('#revised').textContent===("+repr(new)+")")
        assert page.is_visible('#diffContent')
        assert page.text_content('#before')==original
        assert page.locator('#revised img').count()==0
        assert 'Check changes' in page.inner_text('#guard')
        page.click('[data-view=editList]')
        for _ in range(15):
            if not page.locator('.editRow').count(): break
            page.locator('.editRow button').first.click()
        assert page.input_value('#after')==original
        page.fill('#after',original+' ')
        expect(page.locator('#differenceCount')).to_have_text('1 change')
        assert page.locator('#revised .spaceEdit').count()==1
        page.click('#exitReview')
        assert page.input_value('#draft')==original
        assert not errors,errors
        print(width,'comparison passed')
