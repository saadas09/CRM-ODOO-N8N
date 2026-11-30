"""Package tracked source and sanitized acceptance summary, never raw evidence."""
from pathlib import Path
import subprocess, zipfile, hashlib
from setup import ROOT, env_values
out=ROOT/'output/SmartDigital_n8n_Odoo.zip'
out.parent.mkdir(exist_ok=True)
tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
files=[ROOT/n for n in tracked if n and not n.startswith(('evidence/','livrables/','.local/','.git/')) and n!='.env' and not n.endswith(('.pdf','.zip'))]
secrets=[v.encode() for k,v in env_values().items() if ('PASSWORD' in k or 'KEY' in k) and len(v)>10]
for p in files:
    if any(secret in p.read_bytes() for secret in secrets): raise RuntimeError('Secret detected; package refused')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files: z.write(p,p.relative_to(ROOT).as_posix())
    z.writestr('SOURCE_SHA.txt',subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT))
with zipfile.ZipFile(out) as z: assert z.testzip() is None
print(str(out))
print('SHA256 '+hashlib.sha256(out.read_bytes()).hexdigest())
