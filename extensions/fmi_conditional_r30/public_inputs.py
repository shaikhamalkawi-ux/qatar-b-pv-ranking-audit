"""Read only public FMI-derived inputs and verify the explicit input hash manifest."""
from pathlib import Path
import hashlib,json
class PublicInputs:
    def __init__(self, root):
        self.root=Path(root); self.manifest=json.loads((self.root/'INPUT_SHA256.json').read_text())
        assert set(self.manifest)=={p.name for p in self.root.iterdir() if p.is_file() and p.name!='INPUT_SHA256.json'}
        for name,h in self.manifest.items():
            assert hashlib.sha256((self.root/name).read_bytes()).hexdigest()==h,name
    def read(self,name):
        assert name.startswith('results/'); n=name.split('/',1)[1]; assert n in self.manifest
        return (self.root/n).read_bytes()
