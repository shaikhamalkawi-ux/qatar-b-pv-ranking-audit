"""Verify original publisher file identities, then execute the archived FMI replay."""
import argparse, hashlib, subprocess, sys
from pathlib import Path
EXPECTED = {'FMI_Helsinki_PV.csv':('7703e57c832060b8dc6ab94299ecbeeb','900f9c70401d828b9b220dab5892050063c14277cb6d1d39fef4d5ccb69f9d1d'), 'FMI_Kuopio_PV.csv':('9508567b77d598838927970b15705392','aeab52466012b357a5dc233ca5b289c1295dcfa56e43ece6c108297f4713377e')}
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw-dir',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
 for n,(md,sh) in EXPECTED.items():
  h=hashlib.sha256(); m=hashlib.md5()
  with (a.raw_dir/n).open('rb') as f:
   for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b);m.update(b)
  if (m.hexdigest(),h.hexdigest())!=(md,sh): raise ValueError(f'Raw source identity mismatch: {n}')
 subprocess.run([sys.executable,str(Path(__file__).with_name('replay.py')),'--raw-dir',str(a.raw_dir),'--out',str(a.out)],check=True)
if __name__=='__main__':main()
