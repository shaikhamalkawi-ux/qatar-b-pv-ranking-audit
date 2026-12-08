"""Offline Chromium regression tests for actual XLSX downloads and imports."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from verify_workbooks import SPECS
import json,csv,io,zipfile,tempfile,hashlib,xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent
checks=[];errors=[]
def mutate(src,dest,fn):
 with zipfile.ZipFile(src) as zi,zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as zo:
  for n in zi.namelist():zo.writestr(n,fn(n,zi.read(n)))
with tempfile.TemporaryDirectory() as td, sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']); c=b.new_context(viewport={'width':1280,'height':900},accept_downloads=True,offline=True);page=c.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((P/'index.html').read_text())
 for name,(sha,src,blank) in SPECS.items():
  with page.expect_download() as ev:page.locator('[data-workbook="'+name+'"]').click()
  dl=ev.value;assert dl.suggested_filename==name;assert hashlib.sha256(Path(dl.path()).read_bytes()).hexdigest()==sha;checks.append('download_exact_'+name)
  page.locator('#file').set_input_files(str(P/'workbooks'/name))
  if blank:
   page.wait_for_function("document.getElementById('inputState').textContent.includes('Data is empty')");assert not page.locator('#output').is_visible();checks.append('blank_hold');continue
  page.wait_for_function("document.getElementById('inputState').textContent.includes('Structure passes')")
  s=page.locator('#data').input_value();assert list(csv.reader(io.StringIO(s)))==list(csv.reader((P/src).open()));checks.append('value_parity_'+name)
  assert all(not page.locator('#'+key).is_checked() for key in ('support','ratings','frozen'));page.locator('#tol').fill('2');page.locator('#target').fill('80' if src=='example.csv' else '95');page.locator('#budget').fill('2' if src=='example.csv' else '0');page.locator('#run').click();assert 'HOLD' in page.locator('#error').inner_text();assert not page.locator('#output').is_visible();checks.append('readiness_hold_'+name)
  for key in ('support','ratings','frozen'):page.locator('#'+key).check()
  page.locator('#run').click();assert page.locator('#verdict').get_attribute('data-state')=='CORRECTION_ATTAINED'
  with page.expect_download() as ev:page.locator('#exportJSON').click()
  result=json.loads(Path(ev.value.path()).read_text())['results'];expected=(3,5,5,5) if src=='example.csv' else (123,126,127,127);assert (result['baseline'],result['target'],result['lower'],result['upper'])==expected;checks.append('decision_parity_'+name)
 # Real XLSX date serial, inline and shared-string style (XML fixture only; not an output workbook).
 toy=P/'workbooks/PV_Six_Day_Example.xlsx';tmp=Path(td)
 def transform(n,d):
  if n=='xl/worksheets/sheet2.xml':
   s=d.decode();s=s.replace('t="str"><x:v>2026-01-01</x:v>','t="n"><x:v>46023</x:v>');s=s.replace('t="str"><x:v>A</x:v>','t="inlineStr"><x:is><x:t>A</x:t></x:is>');s=s.replace('t="str"><x:v>B</x:v>','t="s"><x:v>0</x:v>');return s.encode()
  if n=='xl/sharedStrings.xml':return d.replace(b' />',b'><x:si><x:t>B</x:t></x:si></x:sst>')
  return d
 fixture=tmp/'excel_dates_and_strings.xlsx';mutate(toy,fixture,transform);page.locator('#file').set_input_files(str(fixture));page.wait_for_function("document.getElementById('inputState').textContent.includes('Structure passes')");assert list(csv.reader(io.StringIO(page.locator('#data').input_value())))==list(csv.reader((P/'example.csv').open()));checks.append('numeric_excel_date_inline_shared_strings')
 # Malformed, incomplete and formula-bearing inputs must clear all previous outputs.
 for name,change in [('formula',lambda n,d:d.replace(b'<x:v>100</x:v>',b'<x:f>50+50</x:f><x:v>100</x:v>',1) if n=='xl/worksheets/sheet2.xml' else d),('missing',lambda n,d:d.replace(b'<x:v>100</x:v>',b'<x:v></x:v>',1) if n=='xl/worksheets/sheet2.xml' else d),('no_data_sheet',lambda n,d:d.replace(b'name="Data"',b'name="Other"') if n=='xl/workbook.xml' else d)]:
  page.locator('#toy').click();page.locator('#run').click();assert page.locator('#output').is_visible();f=tmp/(name+'.xlsx');mutate(toy,f,change);page.locator('#file').set_input_files(str(f));page.wait_for_function("document.getElementById('inputState').className.includes('error')");assert not page.locator('#output').is_visible();assert not page.locator('#support').is_checked();checks.append('reject_'+name)
 f=tmp/'corrupt.xlsx';f.write_bytes(b'not a workbook');page.locator('#file').set_input_files(str(f));page.wait_for_function("document.getElementById('inputState').className.includes('error')");assert not page.locator('#output').is_visible();checks.append('reject_corrupt')
 page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2');checks.append('mobile_layout')
 assert not errors,errors;b.close()
print(json.dumps({'status':'PASS','checks':checks,'count':len(checks),'page_errors':errors,'scope':'Offline automated browser test, not independent human usability.'},indent=2))
