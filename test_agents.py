"""UI tests with intercepted OpenAI-compatible endpoints. Never send a real draft."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

URL = Path('index.html').resolve().as_uri()
ORIGINAL = 'The the study included 12 students.'
PROOF = 'The study included 12 students.'
COPY = 'The study involved 12 students.'
FINAL = 'The study included 12 students in total.'
SAMPLE = 'My personal writing sample.'
PLAN = {'steps': [{'id': 'proof', 'focus': 'Remove the repeated word.'},
                  {'id': 'copy', 'focus': 'Check word choice.'}]}


def exercise(page):
    calls = []
    answers = []

    def chat(route):
        req = route.request
        body = req.post_data_json
        host = req.url.split('/')[2]
        calls.append((host, req.headers.get('authorization'), body))
        result = answers.pop(0)
        route.fulfill(json={'choices': [{'message': {'content': result}, 'finish_reason': 'stop'}]},
                      headers={'Access-Control-Allow-Origin': '*'})

    page.route('**/chat/completions', chat)
    page.goto(URL)
    page.click('#config')
    page.fill('#model', 'writer')
    page.fill('#token', 'writer-secret')
    page.click('#useConfig')
    page.fill('#draft', ORIGINAL)
    page.select_option('#mode', 'Light')
    page.select_option('#workflow', 'team')
    page.click('#advanced > summary')
    page.fill('#sample', SAMPLE)
    page.click('#run')
    expect(page.locator('#teamCost')).to_contain_text('4 calls remaining')
    page.select_option('#agent-proof', 'add')
    page.select_option('#provider', 'Ollama')
    assert not page.input_value('#token')
    page.fill('#token', 'agent-secret')
    page.fill('#model', 'editor')
    page.click('#useConfig')
    page.click('#addAgent')
    page.fill('#model', 'manager')
    page.click('#useConfig')
    assert 'writer' in page.text_content('#connection')
    page.select_option('#agent-plan', '2')
    assert page.input_value('#agent-proof') == '1'
    expect(page.locator('#teamCost')).to_contain_text('3 models')
    assert page.evaluate("$('review').scrollWidth <= $('review').clientWidth")
    page.click('#teamCost')
    assert '11434' in page.inner_text('#teamDestinations') and '1234' in page.inner_text('#teamDestinations')
    page.click('#teamCost')
    assert not calls

    # An invalid plan is all or nothing. No extra calls, arbitrary URLs or partial routing.
    bad = [{'steps': PLAN['steps'][:1]},
           {'steps': PLAN['steps'][:1] * 2},
           {'steps': [PLAN['steps'][0], {'id': 'unknown', 'focus': 'Run another task.'}]}]
    for plan in bad:
        answers.append(json.dumps(plan))
        page.click('#auto')
        expect(page.locator('#notice')).to_contain_text('Invalid plan')
        expect(page.locator('#auto')).to_be_enabled()
        assert page.evaluate('session.i===0 && session.team.focus.size===0')
        assert page.input_value('#draft') == ORIGINAL
    assert [x[2]['model'] for x in calls] == ['manager'] * len(bad)
    calls.clear()

    answers.extend(['```json\n' + json.dumps(PLAN) + '\n```',
                    PROOF + '\n<<<NOTES>>>\nFixed repetition.',
                    COPY + '\n<<<NOTES>>>\nEdited the verb.',
                    FINAL + '\n<<<NOTES>>>\nReconciled the edits.'])
    page.click('#previewStep')
    expect(page.locator('#traceText')).to_contain_text(ORIGINAL)
    assert not calls
    page.click('#sendPending')
    expect(page.locator('#current')).to_contain_text('Proofreading')
    page.click('#closeActivity')
    assert len(calls) == 1
    assert 'Remove the repeated word.' in page.inner_text('#teamRows')
    assert page.is_disabled('#agent-plan')
    assert page.input_value('#agent-proof') == '1'
    assert page.locator('#teamRows select').evaluate_all('els => els.map(x=>x.id)') == [
        'agent-plan', 'agent-proof', 'agent-copy']

    # Cancelling a pending specialist leaves the plan available to resume.
    page.click('#previewStep')
    page.wait_for_selector('#sendPending')
    expect(page.locator('#traceModel')).to_contain_text('editor')
    page.click('#stopActivity')
    page.click('#closeActivity')
    expect(page.locator('#auto')).to_be_enabled()
    assert len(calls) == 1
    page.click('#auto')
    page.wait_for_selector('#finished')
    assert [(host, key, body['model']) for host, key, body in calls] == [
        ('127.0.0.1:1234', 'Bearer writer-secret', 'manager'),
        ('127.0.0.1:11434', 'Bearer agent-secret', 'editor'),
        ('127.0.0.1:1234', 'Bearer writer-secret', 'writer'),
        ('127.0.0.1:1234', 'Bearer writer-secret', 'manager')]
    for _, _, body in calls:
        assert all(value not in str(body) for value in (SAMPLE, 'writer-secret', 'agent-secret'))
    assert [x['id'] for x in json.loads(calls[0][2]['messages'][1]['content'])['steps']] == ['copy', 'proof']
    assert 'Remove the repeated word.' in str(calls[1][2])
    assert PROOF in str(calls[2][2])
    final_data = json.loads(calls[3][2]['messages'][1]['content'])
    assert final_data['original'] == ORIGINAL and final_data['currentDraft'] == COPY
    assert [n['note'] for n in final_data['priorNotes'][1:]] == ['Fixed repetition.', 'Edited the verb.']
    assert page.input_value('#draft') == ORIGINAL and page.input_value('#after') == FINAL
    assert all(model in page.text_content('#log') for model in ['manager', 'writer', 'editor'])
    page.click('#reviewActivity')
    assert 'secret' not in page.text_content('#activity')
    assert 'final review' in page.locator('#requestList option').first.text_content()
    page.click('#closeActivity')
    page.click('#apply')
    assert page.input_value('#draft') == FINAL
    page.click('#undo')
    page.click('#aiTab')
    assert page.input_value('#draft') == ORIGINAL

    # A failed final call can be skipped without discarding completed edits.
    calls.clear()
    answers.extend([json.dumps(PLAN), PROOF + '<<<NOTES>>>ok', COPY + '<<<NOTES>>>ok', 'missing notes'])
    page.click('#run')
    page.click('#auto')
    page.wait_for_selector('#keepTeam')
    page.click('#keepTeam')
    assert page.input_value('#after') == COPY and page.input_value('#draft') == ORIGINAL
    page.click('#exitReview')

    # Fixed order skips both orchestrator calls. A failed specialist retries at the same node.
    calls.clear()
    answers.extend([COPY + '<<<NOTES>>>ok', 'bad response', PROOF + '<<<NOTES>>>ok'])
    page.click('#run')
    page.select_option('#agent-plan', 'off')
    expect(page.locator('#teamCost')).to_contain_text('2 calls remaining')
    page.click('#auto')
    expect(page.locator('#notice')).to_contain_text('Expected')
    assert page.is_disabled('#agent-copy') and not page.is_disabled('#agent-proof')
    page.select_option('#agent-proof', '2')
    page.click('#auto')
    page.wait_for_selector('#finished')
    assert [x[2]['model'] for x in calls] == ['writer', 'editor', 'manager']
    assert page.input_value('#after') == PROOF
    page.click('#exitReview')
    page.click('#config')
    page.click('#forget')
    assert page.evaluate('!teamModels.length && !assignments.size && !journal.length')
    assert 'secret' not in page.evaluate("JSON.stringify(localStorage)")
    assert not answers


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), args=['--no-sandbox'])
    for width in (390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 880})
        page.set_default_timeout(5500)
        errors = []
        page.on('pageerror', lambda e: errors.append(e))
        exercise(page)
        assert not errors, errors
        print(width, 'planning, routing, previews, recovery and comparison passed')
        page.close()
