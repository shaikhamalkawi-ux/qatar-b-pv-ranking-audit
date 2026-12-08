from pathlib import Path
import json,copy,sys
from verify_audit import verify
p=Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/qatar_b_engineer_exports')
expected={'retain':'RETAIN','budget0':'BUDGET_EXCLUDED','budget1':'BUDGET_EXCLUDED','correction':'CORRECTION_ATTAINED','family':'FAMILY_EXCLUDED','tie':'UNRESOLVED','georgia':'CORRECTION_ATTAINED','georgia98':'FAMILY_EXCLUDED'}
results=[];rejected=0
for label,v in expected.items():
 d=json.loads((p/(label+'.json')).read_text());r=verify(d)
 if r['decision']!=v:raise ValueError('Wrong scenario decision')
 results.append(dict(example=label,**r))
 for edit in [lambda a:a.update(lower=a['lower']+1),lambda a:a['frontier'][-1].update(upper=a['upper']+1),lambda a:a['frontierWitnesses'][-1]['blocks'][0]['weights'].__setitem__(0,'2/1'),lambda a:a.update(verdict='UNVERIFIED'),lambda a:a['ledger'][0].update(accepted=not a['ledger'][0]['accepted'])]:
  bad=copy.deepcopy(d);edit(bad['results'])
  try:verify(bad)
  except ValueError:rejected+=1
  else:raise ValueError('Corrupted evidence was accepted: '+label)
print(json.dumps({'status':'PASS','scenarios':results,'corrupt_reports_rejected':rejected},indent=2))
