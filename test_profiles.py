"""Encrypted profile persistence with no live API calls."""
from playwright.sync_api import sync_playwright, expect
import os, threading
from launch import Handler, ThreadingHTTPServer

with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':820})
    errors=[]
    page.on('pageerror',lambda err:errors.append(err))
    page.set_default_timeout(5000)
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    page.click('#config')
    page.select_option('#provider','OpenRouter')
    page.fill('#token','dummy-secret')
    page.fill('#model','fake/chat')
    page.click('#vaultTitle')
    page.fill('#profileName','My profile')
    page.fill('#pass','weak')
    page.click('#saveProfile')
    expect(page.locator('#connectionStatus')).to_contain_text('10 characters')
    page.fill('#pass','example-passphrase')
    page.click('#saveProfile')
    expect(page.locator('#connectionStatus')).to_contain_text('profile saved')
    data=page.evaluate('JSON.stringify(localStorage)')
    assert 'My profile' in data and all(x not in data for x in ['example-passphrase','dummy-secret','fake/chat'])
    page.click('#useConfig')
    expect(page.locator('#run')).to_have_text('Review draft')
    page.reload()
    page.click('#config')
    page.select_option('#profiles','My profile')
    page.fill('#pass','wrong-password')
    page.click('#unlock')
    expect(page.locator('#connectionStatus')).to_contain_text('Could not unlock')
    assert not page.input_value('#token')
    page.fill('#pass','example-passphrase')
    page.click('#unlock')
    expect(page.locator('#connectionStatus')).to_contain_text('Unlocked')
    assert page.input_value('#token')=='dummy-secret'
    assert page.input_value('#model')=='fake/chat'
    assert page.input_value('#provider')=='OpenRouter'
    assert not page.input_value('#pass')
    assert page.evaluate("document.getElementById('settings').scrollWidth<=document.getElementById('settings').clientWidth")
    page.on('dialog',lambda dialog:dialog.accept())
    page.click('#removeProfile')
    assert page.evaluate('localStorage.length')==0
    assert not page.is_visible('#forget')
    page.click('#cancelConfig')
    assert not errors, errors
    print('Encrypted save, reload, wrong passphrase, unlock, mobile and deletion passed')
    server.shutdown()
