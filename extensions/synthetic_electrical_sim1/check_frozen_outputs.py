"""Verify exact numerical artifacts against frozen hashes; fail closed."""
import hashlib, sys
from pathlib import Path
root=Path(__file__).resolve().parent
out=Path(sys.argv[1])
for row in (root/'expected/OUTPUT_SHA256SUMS.txt').read_text().splitlines():
    sha,name=row.split('  ',1)
    actual=hashlib.sha256((out/name).read_bytes()).hexdigest()
    if actual!=sha:raise SystemExit('HOLD: frozen output mismatch '+name)
    print('PASS',name)
