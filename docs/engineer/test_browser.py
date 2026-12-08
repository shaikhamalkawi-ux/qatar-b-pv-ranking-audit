from pathlib import Path
from playwright.sync_api import sync_playwright
import json, tempfile
p=Path(__file__).resolve().parent
checks=[]
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 c=b.new_context(viewport={'width':1280,'height':900},accept_downloads=True,offline=True)
 page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content((p/'index.html').read_text());page.locator('#toy').click();page.locator('#run').click();assert page.locator('#verdict').get_attribute('data-state')=='CORRECTION_ATTAINED';checks.append('offline_default_synthetic')
 page.locator('#output').scroll_into_view_if_needed();page.screenshot(path=str(p/'decision_desktop.png'),full_page=True)
 for case,v in [('retain','RETAIN'),('budget','BUDGET_EXCLUDED'),('family','FAMILY_EXCLUDED'),('tie','UNRESOLVED')]:
  page.locator('summary',has_text='Guided scenarios').click() if not page.locator('[data-case="'+case+'"]').is_visible() else None
  page.locator('[data-case="'+case+'"]').click();page.locator('#run').click();assert page.locator('#verdict').get_attribute('data-state')==v;checks.append('scenario_'+case)
 page.locator('#geo').click();page.locator('#run').click();assert page.locator('#verdict').get_attribute('data-state')=='CORRECTION_ATTAINED';assert '126/132' in page.locator('#source').inner_text();assert '127/132' in page.locator('#frontier').inner_text();checks.append('georgia_nominal')
 page.locator('#target').fill('98');assert not page.locator('#output').is_visible();page.locator('#run').click();assert page.locator('#verdict').get_attribute('data-state')=='FAMILY_EXCLUDED';checks.append('target_stale_clear')
 page.locator('#file').set_input_files(str(p/'example.csv'));page.wait_for_function("document.getElementById('inputState').textContent.includes('Structure passes')");assert not page.locator('#support').is_checked();page.locator('#tol').fill('2');page.locator('#target').fill('80');page.locator('#budget').fill('2');page.locator('#run').click();assert 'HOLD' in page.locator('#error').inner_text();assert not page.locator('#output').is_visible();checks.append('user_upload_readiness_hold')
 for key in ['support','ratings','frozen']:page.locator('#'+key).check()
 page.locator('#run').click();assert page.locator('#verdict').get_attribute('data-state')=='CORRECTION_ATTAINED';checks.append('user_upload_verified_structure')
 for k in ['exportJSON','exportCSV','downloadInput']:
  with page.expect_download() as event:page.locator('#'+k).click()
  d=event.value;fp=Path(d.path());assert fp.stat().st_size>10
  if k=='exportJSON':j=json.loads(fp.read_text());assert j['results']['lower']==5 and j['results']['target']==5 and j['evidenceReadiness']['selfDeclared']
  checks.append(k)
 page.locator('#ratings').uncheck();assert not page.locator('#output').is_visible();checks.append('readiness_revocation_clears_report')
 page.locator('#toy').click();page.locator('#run').click();page.emulate_media(media='print');page.pdf(path=str(p/'worked_example_report.pdf'),format='A4',print_background=True);page.emulate_media(media='screen');checks.append('print_report_generated')
 page.set_viewport_size({'width':390,'height':844});page.locator('#output').scroll_into_view_if_needed();page.screenshot(path=str(p/'decision_mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2');checks.append('mobile_no_horizontal_overflow');assert not errors,errors
 b.close()
(p/'browser_qa.json').write_text(json.dumps({'status':'PASS','checks':checks,'pageErrors':errors,'scope':'Headless Chromium automated tasks; not human usability or operational field validation.'},indent=2)+'\n')
