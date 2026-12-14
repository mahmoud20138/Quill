"""Exercise the inspector in Chromium. All model calls go to local test doubles."""
import json
import os
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Thread

from playwright.sync_api import sync_playwright, expect

from launch import Handler, SECRET

DRAFT = 'My original essay has 12 examples.'
KEY = 'example-private-key'
MODEL = 'local-editor'
BASE = 'http://127.0.0.1:1234/v1'


def configure(page, base):
    page.click('#config')
    page.select_option('#provider', 'Custom')
    page.fill('#base', base)
    page.fill('#token', KEY)
    page.fill('#model', MODEL)
    page.click('#useConfig')
    page.fill('#draft', DRAFT)


def direct(page):
    calls = []

    def reply(route):
        assert route.request.headers['authorization'] == 'Bearer ' + KEY
        body = route.request.post_data_json
        calls.append(body)
        prompt = body['messages'][-1]['content']
        text = 'My edited essay has 12 examples.' if DRAFT in prompt else 'Response to ' + prompt
        message = {'content': text, 'reasoning_content': 'PRIVATE FIELD'}
        result = {'choices': [{'message': message, 'finish_reason': 'stop'}],
                  'usage': {'prompt_tokens': 73, 'completion_tokens': 10, 'total_tokens': 83, 'extra': KEY}}
        route.fulfill(json=result, headers={'Access-Control-Allow-Origin': '*'})

    page.route(BASE + '/**', reply)
    page.goto(Path('index.html').resolve().as_uri())
    page.click('#openActivity')
    expect(page.locator('#activityConnect')).to_be_visible()
    page.click('#closeActivity')
    configure(page, BASE)
    page.click('#optionsBtn')
    page.check('#pauseReview')
    page.click('#doneOptions')
    expect(page.locator('#run')).to_have_text('Preview & send')
    page.click('#run')
    page.wait_for_selector('#sendPending')
    trace = page.locator('#traceText')
    expect(trace).to_contain_text(DRAFT)
    assert not calls
    page.click('#stopActivity')
    expect(page.locator('#traceError')).to_contain_text('before sending')
    assert not calls
    page.click('#closeActivity')
    page.click('#exitReview')
    page.click('#run')
    page.wait_for_selector('#sendPending')
    page.check('#asJSON')
    preview = json.loads(trace.text_content())
    assert preview['model'] == MODEL and not preview['stream']
    assert KEY not in str(preview) and not calls
    assert page.evaluate("$('activity').scrollWidth <= $('activity').clientWidth")
    page.click('#sendPending')
    expect(page.locator('#activityPhase')).to_have_text('Complete')
    assert calls == [preview]
    assert json.loads(trace.text_content())['content'] == 'My edited essay has 12 examples.'
    expect(page.locator('#activityStats')).to_contain_text('83 tokens total')
    for private in [KEY, 'PRIVATE FIELD', 'authorization']:
        assert private not in page.text_content('#activity')
    assert page.input_value('#draft') == DRAFT
    page.uncheck('#asJSON')
    page.click('#closeActivity')
    page.click('#reviewActivity')
    page.click('#showRequest')
    expect(trace).to_contain_text(DRAFT)
    page.click('#closeActivity')
    page.click('#exitReview')
    page.click('#openActivity')
    page.click('#promptBox summary')
    page.fill('#customPrompt', 'Test ' + KEY)
    page.click('#promptSend')
    expect(trace).to_have_text('Response to Test [redacted]')
    assert calls[-1]['messages'] == [{'role': 'user', 'content': 'Test ' + KEY}]
    assert DRAFT not in str(calls[-1])
    page.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText: async t=>window.copied=t}})")
    page.click('#copyTrace')
    assert page.evaluate('window.copied') == 'Response to Test [redacted]'
    page.click('#showRequest')
    assert KEY not in trace.text_content()
    page.select_option('#requestList', index=1)
    expect(trace).to_contain_text('My edited essay')
    page.click('#clearActivity')
    expect(page.locator('#activityEmpty')).to_be_visible()
    assert not trace.text_content() and not page.input_value('#customPrompt')
    page.reload()
    page.click('#openActivity')
    expect(page.locator('#activityEmpty')).to_be_visible()


@contextmanager
def server(handler):
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as http:
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield 'http://127.0.0.1:' + str(http.server_port)
        finally:
            http.shutdown()
            thread.join()


def launcher(page):
    release = Event()
    calls = []

    class Model(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            assert self.path == '/v1/chat/completions'
            assert self.headers['Authorization'] == 'Bearer ' + KEY
            assert self.headers['Accept'] == 'text/event-stream'
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            assert body['stream'] is True
            calls.append(body)
            prompt = body['messages'][-1]['content']
            if prompt == 'rate':
                self.send_response(429)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': {'message': 'Too many calls for ' + KEY}}).encode())
                return
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
            self.end_headers()

            def event(data):
                content = json.dumps(data, ensure_ascii=False)
                self.wfile.write(('data: ' + content + '\r\n\r\n').encode())
                self.wfile.flush()

            event({'choices': [{'delta': {'reasoning_content': 'PRIVATE FIELD'}}]})
            event({'choices': [{'delta': {'content': 'First part'}}]})
            if prompt == 'broken':
                return
            if not release.wait(10):
                return
            event({'choices': [{'delta': {'content': ' مرحبا'}, 'finish_reason': 'stop'}]})
            event({'choices': [], 'usage': {'total_tokens': 42}})
            self.wfile.write(b'data: [DONE]\n\n')

    with server(Model) as base, server(Handler) as url:
        page.goto(url)
        configure(page, base + '/v1')
        page.click('#openActivity')
        page.check('#pauseToggle')
        page.click('#closeActivity')
        page.click('#run')
        page.wait_for_selector('#sendPending')
        page.check('#streamReplies')
        expect(page.locator('#traceModel')).to_contain_text('Streaming requested')
        assert not calls
        page.click('#sendPending')
        trace = page.locator('#traceText')
        try:
            expect(trace).to_have_text('First part')
            expect(page.locator('#activityPhase')).to_have_text('Receiving')
            assert not page.is_visible('#apply')
            assert page.input_value('#draft') == DRAFT
            page.click('#showRequest')
        finally:
            release.set()
        expect(page.locator('#activityPhase')).to_have_text('Complete')
        expect(trace).to_contain_text(DRAFT)
        page.click('#showReply')
        expect(trace).to_have_text('First part مرحبا')
        expect(page.locator('#activityStats')).to_contain_text('42 tokens total')
        assert len(calls) == 1
        assert page.input_value('#after') == 'First part مرحبا'
        page.click('#closeActivity')
        page.click('#exitReview')
        page.click('#openActivity')
        page.click('#promptBox summary')
        for prompt, error in [('broken', 'Stream interrupted'), ('rate', 'HTTP 429')]:
            page.fill('#customPrompt', prompt)
            page.click('#promptSend')
            expect(page.locator('#traceError')).to_contain_text(error)
            for private in [KEY, SECRET, 'PRIVATE FIELD']:
                assert private not in page.text_content('#activity')
        expect(page.locator('#traceError')).to_contain_text('Too many calls for [redacted]')
        assert len(calls) == 3 and page.input_value('#draft') == DRAFT
        page.click('#closeActivity')
        page.click('#config')
        page.click('#forget')
        page.click('#openActivity')
        expect(page.locator('#activityEmpty')).to_be_visible()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), args=['--no-sandbox'])
    for test, width in [(direct, 390), (direct, 1280), (launcher, 1280)]:
        page = browser.new_page(viewport={'width': width, 'height': 850})
        errors = []
        page.on('pageerror', lambda error: errors.append(error))
        page.set_default_timeout(5000)
        test(page)
        assert not errors, errors
        print(test.__name__, width, 'activity checks passed')
        page.close()
