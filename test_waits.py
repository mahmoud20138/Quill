"""Model timeouts, progress and recovery against deliberately stalled local endpoints."""
import json
import os
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from launch import Handler


@contextmanager
def serve(handler):
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as http:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield 'http://127.0.0.1:' + str(http.server_port)
        finally:
            http.shutdown()
            thread.join()


draft = 'The the original essay is unchanged.'
revision = 'The revised essay.'
release = threading.Event()
requests = []
late = threading.Event()


class LocalModel(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST')
        self.send_header('Access-Control-Allow-Headers', 'content-type')
        self.end_headers()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        requests.append(body)
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

        def send(choice):
            self.wfile.write(b'data: ' + json.dumps({'choices': [choice]}).encode() + b'\n\n')
            self.wfile.flush()

        try:
            if body['model'] == 'slow':
                if late.wait(14):
                    send({'delta': {'content': 'Late text'}, 'finish_reason': 'stop'})
                return
            if body['model'] == 'silent':
                # Neither a heartbeat nor a reasoning event is an incomplete essay.
                send({'delta': {'reasoning_content': 'hidden'}})
            else:
                send({'delta': {'content': 'First words'}})
            if body['model'] == 'finished':
                send({'delta': {'content': ' of my essay.'}, 'finish_reason': 'stop'})
            # Leave the connection open even after a finish reason.
            for _ in range(120):
                if release.wait(.05):
                    return
                self.wfile.write(b': keep-alive\n\n')
                self.wfile.flush()
        except OSError:
            pass


def connect(page, model, base=None):
    page.click('#config')
    if base:
        page.fill('#base', base + '/v1')
    page.fill('#model', model)
    page.click('#useConfig')


def default_endpoint(page):
    held, bodies = [], []

    def intercept(route):
        body = route.request.post_data_json
        bodies.append(body)
        if len(bodies) == 1:
            held.append(route)
            return
        route.fulfill(json={'choices': [{'message': {'content': revision}}]},
                      headers={'Access-Control-Allow-Origin': '*'})

    page.route('http://localhost:20128/v1/chat/completions', intercept)
    page.goto(Path('index.html').resolve().as_uri())
    page.evaluate('waitLimits.first=650')
    connect(page, 'local-editor')
    page.fill('#draft', draft)
    page.click('#optionsBtn')
    page.check('#pauseReview')
    page.click('#doneOptions')
    page.click('#run')
    page.wait_for_selector('#sendPending')
    page.wait_for_timeout(800)
    assert not bodies
    expect(page.locator('#streamReplies')).to_be_checked()
    page.click('#sendPending')
    expect(page.locator('#activityPhase')).to_have_text('Timed out')
    assert len(bodies) == 1 and bodies[0]['stream']
    page.click('#closeActivity')
    expect(page.locator('#reviewTitle')).to_have_text('Review timed out')
    assert page.input_value('#draft') == draft
    for route in held:
        route.abort()
    page.click('#retryReview')
    page.click('#sendPending')
    expect(page.locator('#activityPhase')).to_have_text('Complete')
    page.click('#closeActivity')
    expect(page.locator('#after')).to_have_value(revision)
    assert len(bodies) == 2 and not bodies[1]['stream']
    assert page.input_value('#draft') == draft
    page.click('#exitReview')
    page.unroute('http://localhost:20128/v1/chat/completions')


def streams(page, url, model):
    page.goto(url)
    page.evaluate('Object.assign(waitLimits,{first:1600,idle:800,grace:150})')
    page.fill('#draft',draft)
    connect(page, 'stalled', model)
    page.click('#openActivity')
    page.check('#streamReplies')
    page.click('#closeActivity')
    page.click('#run')
    expect(page.locator('#liveDraft')).to_have_text('First words')
    expect(page.locator('#notice')).to_contain_text('stalled')
    assert not page.is_visible('#finished') and page.input_value('#draft') == draft
    page.click('#useOffline')
    expect(page.locator('#reviewTitle')).to_have_text('Offline review')
    expect(page.locator('#after')).to_have_value(draft.replace('The the','The'))
    assert len(requests) == 1 and page.input_value('#draft') == draft
    page.click('#exitReview')
    connect(page, 'finished')
    page.click('#run')
    expect(page.locator('#after')).to_have_value('First words of my essay.')
    page.click('#exitReview')
    connect(page, 'silent')
    page.click('#run')
    expect(page.locator('#reviewTitle')).to_have_text('Review timed out')
    assert 'hidden' not in page.inner_text('#review')
    assert page.input_value('#draft') == draft and len(requests) == 3


with sync_playwright() as pw, serve(LocalModel) as model, serve(Handler) as launcher:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), args=['--no-sandbox'])
    errors = []
    try:
        for width, url in [(390, Path('index.html').resolve().as_uri()), (1280, launcher)]:
            requests.clear()
            page = browser.new_page(viewport={'width': width,'height': 850})
            page.set_default_timeout(4500)
            page.on('pageerror', lambda error: errors.append(error))
            default_endpoint(page)
            streams(page, url, model)
            if width == 1280:
                page.click('#exitReview')
                connect(page, 'slow')
                page.evaluate('waitLimits.first=60000')
                page.click('#run')
                expect(page.locator('#useOffline')).to_be_visible(timeout=11000)
                assert not page.is_visible('#retryReview')
                page.click('#useOffline')
                late.set()
                expect(page.locator('#reviewTitle')).to_have_text('Offline review')
                expect(page.locator('#reviewActivity')).to_be_hidden()
                page.wait_for_function('!live && !controller')
                assert page.input_value('#draft') == draft
                assert page.input_value('#after') == draft.replace('The the','The')
                assert len(requests) == 4
            assert not errors, errors
            page.close()
            print(width, 'silence, stalls, finish reason, offline recovery and explicit retry passed')
    finally:
        release.set()
