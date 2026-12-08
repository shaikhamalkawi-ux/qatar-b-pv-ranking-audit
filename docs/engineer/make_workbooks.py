"""Generate the three input workbooks from the public release's CSVs (artifact_tool)."""
from pathlib import Path
import csv, hashlib, json, zipfile
from artifact_tool import Workbook, SpreadsheetFile
P=Path(__file__).resolve().parent
OUT=P/'workbooks'; OUT.mkdir(exist_ok=True)
TOY=list(csv.reader((P/'example.csv').open()))
GEO=list(csv.reader((P/'Georgia_frozen_nominal.csv').open()))
assert len(TOY)==13 and len(GEO)==661
assert hashlib.sha256((P/'Georgia_frozen_nominal.csv').read_bytes()).hexdigest()=='8b1269261254745a99b3c32d127ccc22928f24e6f795847f6d83017f21a81455'
navy='#163E50'; teal='#087B73'; soft='#E7F3F1'; slate='#536771'
for kind,name,rows in [('blank','PV_Input_Template.xlsx',[TOY[0]]),('toy','PV_Six_Day_Example.xlsx',TOY),('georgia','PV_Georgia_132_Days.xlsx',GEO)]:
    wb=Workbook.create(); intro=wb.worksheets.add('Start Here'); data=wb.worksheets.add('Data')
    intro.merge_cells('A1:D1'); intro.get_range('A1').values=[['PV RANKING AUDIT | Excel input']]; intro.get_range('A1:D1').format={'fill':navy,'font':{'bold':True,'color':'#FFFFFF','size':16},'row_height':32}
    intro.merge_cells('A2:D2'); intro.get_range('A2').values=[[{'blank':'Blank template • replace empty rows with your prepared data','toy':'Six-day teaching example • synthetic data','georgia':'Georgia • 132 retained dates • public-derived nominal data'}[kind]]]; intro.get_range('A2:D2').format={'fill':soft,'font':{'bold':True,'color':navy},'row_height':28}
    lines=[('01 / Prepare','Use comparable daily observed responses and already-frozen model scores. This is not raw telemetry. One row per date and channel.'),('02 / Edit Data','Use the Data sheet only. Keep headers date, candidate, observed, v1, v2; add v3 through v10 in order if needed. Use identical channel sets each day.'),('03 / Preserve values','Use YYYY-MM-DD dates (text or Excel dates). Candidate IDs are text. Positive observed values; signed predictions allowed. Use values only, not formulas.'),('04 / Open the app','https://shaikhamalkawi-ux.github.io/qatar-b-pv-ranking-audit/engineer/'),('05 / Import','Select this XLSX file in step 1. Confirm the three evidence-readiness items. Files stay in your browser. CSV remains an alternative.'),('06 / Requirements',{'blank':'Set your own shortfall %, target % and change budget (0–7).','toy':'Enter 2% shortfall, 80% target, 2 changes. Expected baseline 3/6; target 5/6; certified bounds 5/6; correction feasible.','georgia':'Enter 2% shortfall, 95% target, 0 changes. Expected baseline 123/132; target 126/132; certified bounds 127/132; correction feasible.'}[kind]),('07 / Limits','2–24 channels, 2–10 model columns, ≤500 dates and 12,000 rows. No missing-value filling, retraining, calibration approval, or prospective guarantee.'),('08 / Source',{'blank':'Empty template. No measured data included.','toy':'Synthetic R32 teaching example (six dates × two channels). Arbitrary common score units; no field measurement claim.','georgia':'Deline et al. (2021), PVDAQ System 9069, https://doi.org/10.25984/1846021, CC BY 4.0. Derived frozen scores, not raw measurements.'}[kind]),('09 / Exactness',{'blank':'Excel numbers are limited to 15 significant digits. Store longer decimals and fractions as text.','toy':'Integer example values can be entered as ordinary Excel numbers. Longer exact decimals/fractions should be stored as text.','georgia':'All response and prediction values are exact fractions stored as text, to avoid Excel rounding. Do not convert them to numeric cells. v1=B; v2–v5 B corrections; v6=HGB; v7–v10 HGB corrections.'}[kind]),('10 / Interpretation','A successful retrospective witness is not a future operating schedule. The quick audit uses nominal recorded values, not the separate ±0.5% robust certificate.')]
    for i,(label,body) in enumerate(lines,4):
        intro.get_range(f'A{i}').values=[[label]]; intro.merge_cells(f'B{i}:D{i}');intro.get_range(f'B{i}').values=[[body]]
        intro.get_range(f'A{i}').format={'fill':soft,'font':{'bold':True,'color':navy},'vertical_alignment':'center','wrap_text':True}
        intro.get_range(f'B{i}:D{i}').format={'fill':'#FFFFFF' if i%2==0 else '#F4F7F8','font':{'color':slate},'wrap_text':True,'vertical_alignment':'center'}
        intro.get_range(f'A{i}:D{i}').format.row_height=55 if i in (9,12) else 47
    intro.get_range('A:A').format.column_width=25; intro.get_range('B:D').format.column_width=31
    n=len(rows); k=len(rows[0]); data.get_range_by_indexes(0,0,1,k).values=[rows[0]]
    if n>1:
        values=[r[:2]+([int(x) for x in r[2:]] if kind=='toy' else r[2:]) for r in rows[1:]]
        data.get_range_by_indexes(1,0,len(values),k).values=values
    end=max(n,31) if kind=='blank' else n
    data.get_range(f'A2:B{end}').set_number_format('@')
    if kind=='georgia':data.get_range_by_indexes(1,2,n-1,k-2).set_number_format('@')
    else:data.get_range_by_indexes(1,2,end-1,k-2).set_number_format('0.###############')
    data.get_range_by_indexes(0,0,1,k).format={'fill':teal,'font':{'bold':True,'color':'#FFFFFF'},'row_height':24,'horizontal_alignment':'center'}
    data.get_range('A:A').format.column_width=17; data.get_range('B:B').format.column_width=15
    data.get_range_by_indexes(0,2,end,k-2).format.column_width=39 if kind=='georgia' else 17
    data.freeze_panes.freeze_rows(1)
    if kind=='blank':data.get_range_by_indexes(1,0,30,k).format.fill='#EAF4FA'
    if kind=='toy':
        for i in range(2,n+1,4): data.get_range(f'A{i}:E{min(i+1,n)}').format.fill='#EDF5F4'
    print(kind,wb.inspect({'kind':'table','range':f'Data!A1:E{min(n,5)}','include':'values,formulas','table_max_rows':5,'table_max_cols':5}).ndjson)
    print(wb.inspect({'kind':'match','search_term':'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A','options':{'use_regex':True,'max_results':10}}).ndjson)
    if kind in ('blank','toy'):
        try: wb.render({'sheet_name':'Start Here' if kind=='blank' else 'Data','range':'A1:D13' if kind=='blank' else 'A1:E13','scale':1.3}).save(str(P.parent/f'{kind}_workbook_preview.png'))
        except Exception as e: print('Render failed:',e)
    path=OUT/name; SpreadsheetFile.export_xlsx(wb).save(str(path))
    with zipfile.ZipFile(path) as z: assert z.testzip() is None;print(name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),z.namelist())
