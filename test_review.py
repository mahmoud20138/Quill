"""Run after initializing the style and reader submodules, or use QUILL_SOURCES."""
import os,json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
sources=json.loads(Path('sources.json').read_text())
texts={}
for src in sources:
    key=src['module']
    path=Path('references')/key/'guide.md'
    if 'sha256' in src:
        root=os.getenv('QUILL_SOURCES')
        folder=Path(root)/src['repo'].split('/')[-2] if root else Path('upstream')/key
        path=folder/src['source']
        assert hashlib.sha256(path.read_text().encode()).hexdigest()==src['sha256']
    texts[key]=path.read_text()
order=[s[0] for s in json.loads(Path('stages.json').read_text())]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    for width in (390,1280):
        page=browser.new_page(viewport={'width':width,'height':850})
        page.set_default_timeout(5000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(e))
        calls=[]
        requests=[]
        draft='My original essay has 12 examples.'
        sample='My own sample.'
        def raw(route):
            requests.append(route.request.url)
            assert route.request.method=='GET' and not route.request.post_data
            key='style' if 'codejunkie99' in route.request.url else 'reader'
            route.fulfill(body=texts[key],headers={'Access-Control-Allow-Origin':'*'})
        def model(route):
            req=route.request.post_data_json
            calls.append(req['messages'][1]['content'])
            answer='Draft '+str(len(calls))+'\n<<<NOTES>>>\nNote '+str(len(calls))
            route.fulfill(json={'choices':[{'message':{'content':answer}}]},headers={'Access-Control-Allow-Origin':'*'})
        page.route('https://raw.githubusercontent.com/**',raw)
        page.route('http://127.0.0.1:1234/**',model)
        page.goto(Path('index.html').resolve().as_uri())
        page.fill('#draft',draft)
        page.click('#aiTab')
        page.click('#advanced > summary')
        page.fill('#sample',sample)
        page.click('#aiTab')
        page.select_option('#workflow','full')
        page.click('#run')
        page.wait_for_selector('#work')
        assert '10 of 10' in page.inner_text('#overview'),page.inner_text('#overview')
        assert len(requests)==2
        joined=page.evaluate('combined(session)')
        assert all(texts[k] in joined for k in order)
        assert page.evaluate("document.querySelector('#review').scrollWidth<=document.querySelector('#review').clientWidth")
        page.click('#auto')
        page.fill('#model','mock')
        page.click('#useConfig')
        page.click('#previewStep')
        page.wait_for_selector('#sendPending')
        assert not calls and draft in page.text_content('#traceText')
        page.click('#sendPending')
        page.wait_for_function("document.querySelector('#current').textContent.startsWith('2 /')")
        assert len(calls)==1 and 'Note 1' in page.text_content('#traceText')
        page.click('#closeActivity')
        page.click('#auto')
        page.wait_for_selector('#finished')
        assert len(calls)==10
        for i,k in enumerate(order):
            assert texts[k] in calls[i]
            data=json.loads(calls[i].split('Essay data:\n')[-1].split('\n')[0])
            assert data['original']==draft and len(data['priorNotes'])==i
            assert bool(data['authorSamples'])==(k in ('voice','style'))
            if i==5: assert data['currentDraft']=='Draft 5'
        assert page.input_value('#after')=='Draft 9'
        assert page.text_content('#before')==draft and page.text_content('#revised')=='Draft 9'
        assert 'Check changes' in page.inner_text('#guard')
        page.click('#apply')
        assert page.input_value('#draft')=='Draft 9'
        page.click('#undo')
        assert page.input_value('#draft')==draft
        page.click('#aiTab')
        page.select_option('#mode','Light')
        page.click('#aiTab')
        page.select_option('#workflow','full')
        page.click('#run')
        page.wait_for_selector('#work')
        assert '2 of 2' in page.inner_text('#overview')
        if not page.locator('#reply').is_visible(): page.click('#manual > summary')
        page.fill('#reply','broken')
        page.click('#advance')
        assert 'Expected' in page.inner_text('#notice')
        page.fill('#reply','Edited.\n<<<NOTES>>>\nCorrected.')
        page.click('#advance')
        assert 'Edited.' in page.input_value('#stageText')
        page.click('#exitReview')
        page.reload()
        page.unroute('https://raw.githubusercontent.com/**')
        page.route('https://raw.githubusercontent.com/**',lambda r:r.fulfill(body='tampered',headers={'Access-Control-Allow-Origin':'*'}))
        page.fill('#draft',draft)
        page.click('#aiTab')
        page.select_option('#workflow','full')
        page.click('#run')
        page.wait_for_selector('#work')
        assert '8 of 10' in page.inner_text('#overview')
        assert 'tampered' not in page.evaluate('combined(session)')
        for k in ('style','reader'):
            page.set_input_files('#load-'+k,{'name':'SKILL.md','mimeType':'text/plain','buffer':texts[k].encode()})
            page.wait_for_selector('#load-'+k,state='detached')
        assert '10 of 10' in page.inner_text('#overview')
        assert all(texts[k] in page.evaluate('combined(session)') for k in order)
        # Run every guide with the original files, a separate encrypted profile
        # for the orchestrator and a voice sample limited to the two voice roles.
        page.click('#exitReview')
        page.click('#config')
        page.fill('#model','team-lead')
        page.fill('#token','lead-secret')
        page.click('#vaultTitle')
        page.fill('#profileName','Lead')
        page.fill('#pass','a test passphrase')
        page.click('#saveProfile')
        page.wait_for_selector('#connectionStatus:has-text("profile saved")')
        page.fill('#token','main-secret')
        page.fill('#model','specialist')
        page.click('#useConfig')
        page.select_option('#workflow','team')
        if not page.is_visible('#sample'):
            page.click('#advanced > summary')
        page.fill('#sample',sample)
        page.click('#run')
        page.wait_for_selector('#teamRows select')
        assert '10 of 10' in page.inner_text('#overview')
        page.click('#addAgent')
        page.select_option('#profiles','Lead')
        page.fill('#pass','a test passphrase')
        page.click('#unlock')
        page.wait_for_selector('#connectionStatus:has-text("Unlocked")')
        page.click('#useConfig')
        page.select_option('#agent-plan','1')
        assert page.locator('#teamRows select').count()==11
        assert '12 calls' in page.inner_text('#teamCost')
        team=[]
        def run_team(route):
            messages=route.request.post_data_json
            content=messages['messages'][1]['content']
            n=len(team)
            team.append((messages['model'],route.request.headers.get('authorization'),content))
            answer='Revision '+str(n)+'\n<<<NOTES>>>\nNotes '+str(n)
            if not n:
                answer=json.dumps({'steps':[{'id':k,'focus':'Check '+k} for k in order]})
            route.fulfill(json={'choices':[{'message':{'content':answer}}]},headers={'Access-Control-Allow-Origin':'*'})
        page.route('http://127.0.0.1:1234/**',run_team)
        page.click('#auto')
        page.wait_for_selector('#finished',timeout=15000)
        assert len(team)==12
        for i,(model,key,text) in enumerate(team):
            if i in (0,11):
                assert (model,key)==('team-lead','Bearer lead-secret')
                assert sample not in text and draft in text
                continue
            k=order[i-1]
            assert (model,key)==('specialist','Bearer main-secret')
            assert texts[k] in text
            data=json.loads(text.split('Essay data:\n')[-1].split('\n')[0])
            assert data['focus']=='Check '+k and len(data['priorNotes'])==i
            assert (data['authorSamples']==sample)==(k in ('voice','style'))
        assert json.loads(team[-1][2])['currentDraft']=='Revision 9'
        assert page.input_value('#after')=='Revision 11' and page.input_value('#draft')==draft
        assert not errors,errors
        print(width,'passed: 10 sources, chaining, manual steps, checksums, fallback and 12-call team')
