"""No external API calls. Verify independent estimates and invalidation."""
import os, json, threading
from unittest.mock import patch
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from launch import Handler, ThreadingHTTPServer

endpoint='https://api.sapling.ai/api/v1/aidetect'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    for width in [390,1280]:
        calls=[]
        errors=[]
        def detect(route):
            req=route.request
            calls.append((req.headers,req.post_data_json))
            answers=[{'score':0.9,'ai_fraction':0.213,'low_confidence':True},{'ai_fraction':0.57},{'ai_fraction':None},{'score':0.1},{'score':0.8016229165451867,'ai_fraction':1.0,'verdict':'ai',
                     'low_confidence':True,'low_confidence_reasons':['short_text']},
                     {'score':0.99999,'ai_fraction':0.99999},{}]
            route.fulfill(json=answers[len(calls)-1],headers={'Access-Control-Allow-Origin':'*'})
        p=browser.new_page(viewport={'width':width,'height':900})
        p.on('pageerror',lambda e:errors.append(e))
        p.route(endpoint,detect)
        p.goto(Path('index.html').resolve().as_uri())
        p.set_default_timeout(3500)
        p.fill('#draft','An old draft.')
        p.click('#detectDraft')
        assert not calls
        p.fill('#detectorKey','dummy-key')
        p.click('#scan')
        expect(p.locator('#percentages')).to_contain_text('21.3% flagged')
        assert '78.7% unflagged' in p.inner_text('#percentages')
        assert 'Low confidence' in p.inner_text('#percentages')
        assert len(calls)==1 and calls[0][0]['authorization']=='Bearer dummy-key'
        assert calls[0][1]==dict(text='An old draft.',zero_retention=True,sent_scores=False)
        p.fill('#after','An edited draft.')
        expect(p.locator('#wordShare')).to_contain_text('33%')
        p.click('#scan')
        expect(p.locator('#percentages')).to_contain_text('57% flagged')
        assert len(calls)==2 and calls[1][1]['text']=='An edited draft.'
        assert p.evaluate('document.querySelector("#review").scrollWidth<=document.querySelector("#review").clientWidth')
        p.fill('#after','Rewritten.')
        assert '57%' not in p.inner_text('#percentages')
        p.click('#scan')
        expect(p.locator('#percentages')).to_contain_text('Insufficient evidence')
        p.fill('#after','Other.')
        p.click('#scan')
        expect(p.locator('#scanMessage')).to_contain_text('No estimate shown')
        assert '10%' not in p.text_content('#percentages')
        p.fill('#after','Documented example.')
        p.click('#scan')
        expect(p.locator('#percentages')).to_contain_text('100% flagged')
        text=p.text_content('#detector')
        assert 'short passage' in text and '100% flagged' in text
        for removed in ('80.2%', '0.801622', 'Document AI score', 'Document score', 'how AI-like', ' · AI'):
            assert removed not in text, removed
        assert p.evaluate("Array.from(scanCache.values()).every(x=>!('score' in x)&&!('verdict' in x))")
        p.fill('#after','Near the limit.')
        p.click('#scan')
        expect(p.locator('#percentages')).to_contain_text('>99.9% flagged')
        p.fill('#after','Bad response.')
        p.click('#scan')
        expect(p.locator('#scanMessage')).to_contain_text('No estimate shown')
        p.click('#exitReview')
        expect(p.locator('#detectorKey')).to_have_value('')
        assert not errors,errors
        print(width,'detector checks passed')
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server,patch('launch.build_opener') as opener:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        response=opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value=b'{"ai_fraction":0.4}'
        p=browser.new_page()
        p.goto(f'http://127.0.0.1:{server.server_port}/')
        p.click('#example')
        p.click('#detectDraft')
        p.fill('#detectorKey','dummy-key')
        p.click('#scan')
        expect(p.locator('#percentages')).to_contain_text('40% flagged')
        request=opener.return_value.open.call_args.args[0]
        assert request.full_url==endpoint and request.get_header('Authorization')=='Bearer dummy-key'
        assert json.loads(request.data)['zero_retention']
        server.shutdown()
        print('Launcher detector route passed')
