from pathlib import Path
import zipfile,json,csv,io,hashlib,base64
p=Path(__file__).resolve().parent
import sys
z=Path(sys.argv[1]) if len(sys.argv)>1 else p/'Georgia_R32_Public_FrozenProof.zip'
assert hashlib.sha256(z.read_bytes()).hexdigest()=='4d59bf21ae23839f255d2cc53fb41b597e20a8049364b947d6ff8427ed3e522d'
with zipfile.ZipFile(z) as f: d=json.loads(f.read('evidence/inputs/Georgia_frozen.json'))
s=io.StringIO(newline=''); w=csv.writer(s,lineterminator='\n');w.writerow(['date','candidate','observed']+[f'v{i}' for i in range(1,11)])
for i,date in enumerate(d['dates']):
 for j,(y,v) in enumerate(zip(d['Y'][i],d['V'][i])):w.writerow([date,f'C{j+1}',y,*v])
geo=s.getvalue();(p/'Georgia_frozen_nominal.csv').write_text(geo)
toy=[(100,90,102,100,94,100),(100,91,104,100,94,100),(90,100,106,100,98,100),(91,100,106,100,98,100),(100,90,98,100,94,100),(100,90,102,100,94,100)]
s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\n');w.writerow(['date','candidate','observed','v1','v2'])
for i,(a,b,p1,p2,p3,p4) in enumerate(toy,1):
 w.writerow([f'2026-01-{i:02}','A',a,p1,p3]);w.writerow([f'2026-01-{i:02}','B',b,p2,p4])
toy=s.getvalue();(p/'example.csv').write_text(toy)
workbooks={f.name:base64.b64encode(f.read_bytes()).decode('ascii') for f in sorted((p/'workbooks').glob('*.xlsx'))}
assert len(workbooks)==3
html=(p/'template.html').read_text().replace('/*CORE*/',(p/'engineer-core.js').read_text()).replace('/*EXAMPLES*/','const EXAMPLES='+json.dumps({'toy':toy,'georgia':geo},ensure_ascii=True).replace('</','<\\/')+';').replace('/*EXCEL_READER*/',(p/'excel-reader.js').read_text()).replace('/*WORKBOOKS*/','const EXCEL_FILES='+json.dumps(workbooks,sort_keys=True)+';').replace('/*UI*/',(p/'engineer-ui.js').read_text())
(p/'index.html').write_text(html)
