"""Test the single review action, with no internet or configured model."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    for width in (320, 390, 1280):
        p = browser.new_page(viewport={'width': width, 'height': 880})
        p.set_default_timeout(3500)
        errors, sent = [], []
        p.on('pageerror', lambda e: errors.append(e))
        p.on('request', lambda r: sent.append(r.url) if r.url.startswith('http') else None)
        p.goto(Path('index.html').resolve().as_uri())
        assert p.locator('button.primary:visible').count() == 1
        assert p.is_disabled('#run') and p.is_disabled('#compare')
        assert not p.is_visible('#sample')
        p.click('#example')
        original = p.input_value('#draft')
        assert not p.is_visible('#example') and not p.is_disabled('#run')
        p.click('#run')
        assert p.is_visible('#finished')
        assert p.input_value('#draft') == original
        edited = p.input_value('#after')
        assert edited.startswith('To understand') and 'The the' not in edited and 'Because' in edited
        expect(p.locator('#differenceCount')).to_have_text('3 changes')
        p.click('#apply')
        assert p.input_value('#draft') == edited
        p.click('#undo')
        assert p.input_value('#draft') == original
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.click('#optionsBtn')
        for mode, n in [('Light',2), ('Balanced',10), ('Deep',10)]:
            p.select_option('#mode',mode)
            assert p.locator('#stages input:checked').count() == n
            p.click('#prepare')
            expect(p.locator('#copy')).to_be_enabled()
            prompt = p.input_value('#prompt')
            assert mode in prompt and json.loads(prompt.split('\n\n')[-1])['draft'] == original
            p.click('#copy')
            p.click('#closeBtn')
        p.click('#doneOptions')
        assert p.input_value('#mode') == 'Deep'
        with p.expect_download() as down:
            p.click('#save')
        assert down.value.path().read_text() == original
        p.fill('#draft','Plain text.')
        p.press('#draft','Control+Enter')
        expect(p.locator('#differenceCount')).to_have_text('No differences')
        assert p.is_disabled('#apply')
        p.click('#exitReview')
        p.fill('#draft','Word ' * 37)
        p.click('#run')
        expect(p.locator('#overview')).to_contain_text('long sentence')
        assert not sent, sent
        assert not errors, errors
        print(width,'one-click offline review, undo, options, prompt and download passed')
        p.close()
