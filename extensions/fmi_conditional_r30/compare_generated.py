"""Verify regenerated full ledger and certificate digests against the frozen release."""
from pathlib import Path
import sys,json,hashlib
root=Path(__file__).resolve().parent
expected=json.loads((root/'expected/GENERATED_SHA256.json').read_text())
for name,h in expected.items():
    actual=hashlib.sha256((Path(sys.argv[1])/name).read_bytes()).hexdigest()
    assert actual==h,(name,actual,h)
    print(name,'PASS')
