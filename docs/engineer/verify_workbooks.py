"""Verify the exact three locked workbook payloads against the canonical CSV arrays."""
from pathlib import Path
import csv, hashlib, json, zipfile, xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent
N={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
Q='{http://schemas.openxmlformats.org/package/2006/relationships}'
S='{'+N['s']+'}'
SPECS={'PV_Input_Template.xlsx':('fa434ad33b1f911d35db4726781b42342a2b04e9d7f4a05eda9163009e043350','example.csv',True),'PV_Six_Day_Example.xlsx':('901001eac480872e3b369ae6c0c5ca2d3d5cc1cb6ae99b762c7e80b887c17106','example.csv',False),'PV_Georgia_132_Days.xlsx':('037f6cb127573b61e1e63dee748f48358341b5a9cf6657bccd7994ac518f9833','Georgia_frozen_nominal.csv',False)}
def read_data(p):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  assert all(not any(x in n.lower() for x in ('vba','externallinks','activex','.bin')) for n in z.namelist())
  wb=ET.fromstring(z.read('xl/workbook.xml')); rel=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
  sheet=[s for s in wb.findall('.//s:sheet',N) if s.get('name')=='Data']; assert len(sheet)==1
  target=[r.get('Target') for r in rel if r.get('Id')==sheet[0].get(R+'id')][0];target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
  ss=[]
  if 'xl/sharedStrings.xml' in z.namelist(): ss=[''.join(t.text or '' for t in s.iter(S+'t')) for s in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',N)]
  rows=[]; sheet=ET.fromstring(z.read(target))
  assert not sheet.findall('.//s:f',N)
  for row in sheet.findall('.//s:row',N):
   cells={}
   for c in row.findall('s:c',N):
    v=c.findtext('s:v','',N);t=c.get('t','n');v=ss[int(v)] if t=='s' else ''.join(x.text or '' for x in c.iter(S+'t')) if t=='inlineStr' else v
    if v:cells[c.get('r').rstrip('0123456789')]=v
   if cells:
    rowvals=[cells.get(chr(65+i),'') for i in range(13)]; rows.append(rowvals[:max(i+1 for i,x in enumerate(rowvals) if x)])
  return rows
if __name__=='__main__':
 out=[]
 for name,(h,src,blank) in SPECS.items():
  p=P/'workbooks'/name;assert hashlib.sha256(p.read_bytes()).hexdigest()==h
  expected=list(csv.reader((P/src).open()));expected=expected[:1] if blank else expected
  rows=read_data(p);assert rows==expected,(name,'value mismatch')
  out.append({'file':name,'sha256':h,'rows':len(rows)-1,'cells':sum(len(r) for r in rows)-len(rows[0]),'match':True})
 print(json.dumps({'status':'PASS','workbooks':out},indent=2))
