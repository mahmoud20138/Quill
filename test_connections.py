"""Exercise both direct and loopback modes without real credentials or provider charges."""
import json, threading, os
from pathlib import Path
from playwright.sync_api import sync_playwright
from launch import Handler, ThreadingHTTPServer, allowed

assert not allowed('https://example.org/v1')
assert not allowed('http://127.0.0.1:8080@other.example/v1')
assert not allowed('http://127.0.0.1:8080/admin')
calls=[]
class Mock(Handler):
    def handle_call(self):
        data=json.loads(self.rfile.read(int(self.headers['Content-Length']))) if self.command=='POST' else {}
        calls.append((self.path,self.headers.get('Authorization'),data))
        if self.headers.get('Authorization')!='Bearer dummy-test':
            return self.reply(401)
        if self.path=='/v1/models':
            return self.reply(200,b'{"data":[{"id":"test-model"}]}')
        if self.path!='/v1/chat/completions':
            return self.reply(404)
        answer='OK' if len(data['messages'])==1 else 'Revised sentence.'
        self.reply(200,json.dumps({'choices':[{'message':{'content':answer}}]}).encode())
    do_GET=do_POST=handle_call

def start(handler):
    server=ThreadingHTTPServer(('127.0.0.1',0),handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server

server=start(Handler)
mock=start(Mock)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':390,'height':850})
    errors=[]
    p.on('pageerror',lambda e:errors.append(e))
    p.set_default_timeout(5000)
    p.goto(f'http://127.0.0.1:{server.server_port}/')
    p.fill('#draft','Private essay text')
    p.click('#config')
    assert p.input_value('#provider')=='Custom'
    assert p.input_value('#base')=='http://localhost:20128/v1'
    assert p.is_editable('#base') and not p.input_value('#token')
    p.fill('#base',f'http://127.0.0.1:{mock.server_port}/v1/chat/completions')
    p.fill('#token','bad')
    p.click('#discover')
    p.wait_for_selector('#connectionStatus:has-text("401")')
    p.fill('#token','dummy-test')
    p.click('#discover')
    p.wait_for_selector('#connectionStatus:has-text("models listed")')
    assert p.input_value('#model')=='test-model'
    p.click('#ping')
    p.wait_for_selector('#connectionStatus:has-text("successfully")')
    assert 'Private essay' not in str(calls)
    assert calls[-1][2]['messages']==[{'role':'user','content':'Reply with OK.'}]
    p.click('#useConfig')
    p.click('#run')
    p.wait_for_selector('#finished')
    assert p.input_value('#after')=='Revised sentence.'
    assert p.text_content('#before')=='Private essay text' and p.text_content('#revised')=='Revised sentence.'
    assert 'Private essay' in str(calls[-1][2])
    p.click('#apply')
    p.click('#undo')
    assert p.input_value('#draft')=='Private essay text'
    p.click('#config')
    p.select_option('#provider','OpenAI')
    assert p.input_value('#token')==''
    p.click('#forget')
    assert 'Offline review' in p.inner_text('#connection')
    print('Loopback bridge, 401, model list, test privacy, one-click edit and disconnect passed')
    p.goto(Path('index.html').resolve().as_uri())
    p.click('#config')
    assert p.input_value('#provider')=='Custom' and p.input_value('#base')=='http://localhost:20128/v1'
    p.fill('#token','dummy-test')
    p.fill('#base','http://localhost:9999/v1')
    assert not p.input_value('#token')
    p.select_option('#provider','LM Studio')
    assert p.input_value('#base')=='http://127.0.0.1:1234/v1'
    seen=[]
    def intercept(route):
        seen.append((route.request.url,route.request.headers.get('authorization')))
        route.fulfill(json={'choices':[{'message':{'content':'OK'}}]},headers={'Access-Control-Allow-Origin':'*'})
    p.route('**/chat/completions',intercept)
    providers=json.loads(Path('providers.json').read_text())
    for name,base in providers.items():
        if not base:continue
        p.select_option('#provider',name)
        p.fill('#token','dummy-test')
        p.fill('#model','fake')
        p.click('#ping')
        p.wait_for_selector('#connectionStatus:has-text("successfully")')
        assert seen[-1]==(base.rstrip('/')+'/chat/completions','Bearer dummy-test')
    p.unroute('**/chat/completions')
    for status,body,reason in [(429,'{}','429'),(504,'{}','504'),(200,'not JSON','Expected JSON'),
                               (200,'{"choices":[{"message":{"content":[]}}]}','No text response'),
                               (200,'{"error":"internal"}','Provider returned an error')]:
        p.route('**/chat/completions',lambda route:route.fulfill(status=status,body=body,headers={'Access-Control-Allow-Origin':'*'}),times=1)
        p.click('#ping')
        p.wait_for_selector(f'#connectionStatus:has-text("{reason}")')
    assert not errors,errors
    print('All seven provider URLs and authorization headers passed with intercepted requests')
mock.shutdown()
server.shutdown()
