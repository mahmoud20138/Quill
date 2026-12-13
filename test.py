import os
from playwright.sync_api import sync_playwright
from pathlib import Path
import json
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'),args=['--no-sandbox'])
 for w in (390,1280):
  p=b.new_page(viewport={'width':w,'height':880})
  errors=[]
  p.on('pageerror',lambda e:errors.append(e))
  p.goto(Path('index.html').resolve().as_uri())
  p.set_default_timeout(2500)
  p.click('#example')
  assert p.locator('.card').count()==3
  old=p.input_value('#draft')
  p.locator('.card button').first.click()
  assert p.locator('.card').count()==2
  p.click('#undo')
  assert p.input_value('#draft')==old
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  for mode,n in [('Light',2),('Balanced',10),('Deep',10)]:
   p.select_option('#mode',mode)
   assert p.locator('input:checked').count()==n
   if not p.locator('#prepare').is_visible(): p.click('#advanced > summary')
   p.click('#prepare')
   v=p.input_value('#prompt')
   assert mode in v and json.loads(v.split('Input data:\n')[1])['draft']==old
   p.click('#copy')
   p.click('#closeBtn')
  with p.expect_download() as down:p.click('#save')
  assert down.value.path().read_text()==old
  assert not errors,errors
  print(w,'OK')
