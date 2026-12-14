"""Use pinned sources and a mock provider to verify single-request editing."""
import hashlib
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

sources = json.loads(Path('sources.json').read_text())
stages = json.loads(Path('stages.json').read_text())
texts = {}
for src in sources:
    key = src['module']
    path = Path('references') / key / 'guide.md'
    if 'sha256' in src:
        root = os.getenv('QUILL_SOURCES')
        folder = Path(root) / src['repo'].split('/')[-2] if root else Path('upstream') / key
        path = folder / src['source']
        assert hashlib.sha256(path.read_text().encode()).hexdigest() == src['sha256']
    texts[key] = path.read_text()

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    for width in (390,1280):
        page = browser.new_page(viewport={'width':width,'height':850})
        page.set_default_timeout(5000)
        errors, calls, requests = [], [], []
        page.on('pageerror',lambda e:errors.append(e))
        draft = 'My original essay has 12 examples.'
        sample = 'My own sample.'
        revised = 'My revised essay has 12 examples.'

        def raw(route):
            requests.append(route.request.url)
            assert route.request.method == 'GET' and not route.request.post_data
            assert not route.request.headers.get('authorization')
            key = 'style' if 'codejunkie99' in route.request.url else 'reader'
            route.fulfill(body=texts[key], headers={'Access-Control-Allow-Origin':'*'})

        def model(route):
            calls.append(route.request.post_data_json)
            assert route.request.headers['authorization'] == 'Bearer test-key'
            route.fulfill(json={'choices':[{'message':{'content':revised}}]},
                          headers={'Access-Control-Allow-Origin':'*'})

        def connect():
            page.click('#config')
            assert page.input_value('#provider') == 'Custom'
            assert page.input_value('#base') == 'http://localhost:20128/v1'
            page.fill('#token','test-key')
            page.fill('#model','editor')
            page.click('#useConfig')

        def run():
            count = len(calls)
            page.click('#run')
            page.wait_for_selector('#finished')
            assert len(calls) == count + 1
            assert calls[-1]['model'] == 'editor' and 'test-key' not in str(calls[-1])
            assert page.text_content('#before') == page.input_value('#draft') == draft
            assert page.input_value('#after') == page.text_content('#revised') == revised
            assert page.evaluate("$('review').scrollWidth <= $('review').clientWidth")
            return calls[-1]['messages']

        page.route('https://raw.githubusercontent.com/**',raw)
        page.route('http://localhost:20128/**',model)
        page.goto(Path('index.html').resolve().as_uri())
        page.fill('#draft',draft)
        connect()
        assert not calls and not requests
        assert not page.locator('#workflow,#teamPane,#previewStep').count()
        messages = run()
        assert all(task in messages[0]['content'] for _,_,task in stages)
        assert json.loads(messages[1]['content']) == {'draft':draft,'sample':''}
        assert not requests
        page.click('#apply')
        assert page.input_value('#draft') == revised
        page.click('#undo')
        assert page.input_value('#draft') == draft

        page.click('#optionsBtn')
        page.locator('#options summary').first.click()
        page.fill('#sample',sample)
        page.click('#total')
        page.check('#fullGuides')
        page.click('#doneOptions')
        messages = run()
        assert len(requests) == 2
        assert all(text in messages[1]['content'] for text in texts.values())
        assert sample in messages[1]['content']
        assert '10 full guides' in page.text_content('#overview')
        page.click('#exitReview')

        page.click('#optionsBtn')
        page.select_option('#mode','Light')
        page.click('#doneOptions')
        messages = run()
        assert sample not in messages[1]['content']
        assert messages[1]['content'].count('BEGIN REFERENCE ·') == 2
        assert len(requests) == 2
        page.click('#exitReview')
        page.click('#optionsBtn')
        page.check('#offlineOnly')
        page.click('#doneOptions')
        page.click('#run')
        page.wait_for_selector('#finished')
        assert len(calls) == 3 and len(requests) == 2
        page.click('#exitReview')

        page.reload()
        page.unroute('https://raw.githubusercontent.com/**')
        page.route('https://raw.githubusercontent.com/**', lambda r:r.fulfill(
            body='UNVERIFIED_CONTENT',headers={'Access-Control-Allow-Origin':'*'}))
        connect()
        page.fill('#draft',draft)
        page.click('#optionsBtn')
        page.click('#total')
        page.check('#fullGuides')
        page.click('#doneOptions')
        messages = run()
        assert 'UNVERIFIED_CONTENT' not in str(messages)
        assert 'local alternatives' in page.inner_text('#overview')
        assert len(calls) == 4
        assert not errors,errors
        print(width,'single model, all ten guides, private sample, offline override and checksums passed')
        page.close()
