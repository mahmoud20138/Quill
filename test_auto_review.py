"""Use intercepted responses only. No editing or detector account required."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    for w in (390,1280):
        p=b.new_page(viewport={'width':w,'height':900})
        errors=[]
        p.on('pageerror',lambda e:errors.append(e))
        p.set_default_timeout(4500)
        p.goto(Path('index.html').resolve().as_uri())
        p.click('#config')
        p.fill('#model','mock')
        p.click('#useConfig')
        old='A journal can help students notice which passages they revise. '*10+'Only 12 people responded.'
        drafts=[old.replace('A journal',a) for a in ['My journal','Writing','A diary','A notebook']]
        calls=[]
        def edit(route):
            calls.append('edit')
            body=route.request.post_data_json
            assert 'dummy-key' not in str(body)
            route.fulfill(json={'choices':[{'message':{'content':edits.pop(0)},'finish_reason':'stop'}]},headers={'Access-Control-Allow-Origin':'*'})
        def score(route):
            calls.append('score')
            fraction=scores.pop(0)
            route.fulfill(json={'ai_fraction':fraction,'score':0.12345,'verdict':'ai','low_confidence':fraction==0.99},headers={'Access-Control-Allow-Origin':'*'})
        p.route('**/chat/completions',edit)
        p.route('**/aidetect',score)
        def run():
            calls.clear()
            p.fill('#draft',old)
            p.click('#detectDraft')
            p.fill('#detectorKey','dummy-key')
            p.click('#loopBox summary')
            assert p.evaluate('document.querySelector("#review").scrollWidth<=document.querySelector("#review").clientWidth')
            assert not calls
            p.click('#startLoop')
            expect(p.locator('#startLoop')).to_be_enabled()
        scores=[1,.55,.15]
        edits=drafts[:2]
        run()
        expect(p.locator('#loopStatus')).to_contain_text('Target reached')
        assert calls==['score','edit','score','edit','score']
        assert p.input_value('#after')==drafts[1] and p.input_value('#draft')==old
        assert '85% unflagged' in p.inner_text('#versions')
        assert '12.3%' not in p.text_content('#detector')
        assert 'document ai score' not in p.text_content('#detector').lower()
        p.locator('#versions button').first.click()
        assert p.input_value('#after')==old
        p.click('#exitReview')
        scores=[1,.65,.81,.9]
        edits=drafts[:3]
        run()
        assert 'without improvement' in p.inner_text('#loopStatus') and p.input_value('#after')==drafts[0]
        p.click('#exitReview')
        scores=[.1]
        edits=[]
        run()
        assert calls==['score'] and 'Already' in p.inner_text('#loopStatus')
        p.click('#exitReview')
        scores=[.99]
        run()
        assert calls==['score'] and 'Low confidence' in p.inner_text('#loopStatus')
        p.click('#exitReview')
        scores=[1]
        edits=[old.replace('12','13'),old]
        run()
        assert calls==['score','edit','edit'] and 'repeated' in p.inner_text('#loopStatus')
        assert p.input_value('#after')==old and not errors,errors
        p.click('#exitReview')
        scores=[1,1,1]
        edits=drafts[:2]
        run()
        assert len(calls)==5 and 'without improvement' in p.inner_text('#loopStatus')
        assert p.input_value('#after')==old
        p.click('#exitReview')
        scores=[1,.91,.82,.73]
        edits=drafts[:3]
        run()
        assert 'Round limit reached' in p.inner_text('#loopStatus') and len(calls)==7
        assert p.input_value('#after')==drafts[2]
        p.click('#exitReview')
        # A review preview gates each LLM request. The detector is a separate service.
        p.click('#optionsBtn')
        p.check('#pauseReview')
        p.click('#doneOptions')
        calls.clear()
        scores=[1,.55,.15]
        edits=drafts[:2]
        p.click('#detectDraft')
        p.fill('#detectorKey','dummy-key')
        p.click('#loopBox summary')
        p.click('#startLoop')
        p.wait_for_selector('#sendPending')
        assert calls==['score']
        p.click('#sendPending')
        expect(p.locator('#requestList option').first).to_contain_text('round 2/')
        assert calls==['score','edit','score']
        p.select_option('#requestList',index=1)
        expect(p.locator('#traceText')).to_contain_text('My journal')
        p.click('#sendPending')  # Back to the pending preview, without sending it.
        expect(p.locator('#sendPending')).to_have_text('Send request')
        assert calls==['score','edit','score']
        p.click('#sendPending')
        expect(p.locator('#loopStatus')).to_contain_text('Target reached')
        assert calls==['score','edit','score','edit','score']
        p.click('#closeActivity')
        p.click('#exitReview')
        p.click('#optionsBtn')
        p.uncheck('#pauseReview')
        p.click('#doneOptions')
        held=[]
        p.route('**/chat/completions',lambda route:held.append(route))
        scores=[1]
        p.click('#detectDraft')
        p.fill('#detectorKey','dummy-key')
        p.click('#loopBox summary')
        p.click('#startLoop')
        expect(p.locator('#loopStatus')).to_contain_text('editing')
        p.click('#stopLoop')
        for route in held: route.abort()
        expect(p.locator('#startLoop')).to_be_enabled()
        assert 'Stopped' in p.inner_text('#loopStatus') and p.input_value('#after')==old
        assert not errors,errors
        print(w,'auto review passed')
