"""Reproducible local installation; waits for service readiness without exposing secrets."""
import subprocess,sys,time,urllib.request
from setup import ROOT,env_values

def run(*args):subprocess.run(args,cwd=ROOT,check=True)
def ready(url):
    for attempt in range(180):
        try:
            with urllib.request.urlopen(url,timeout=5) as r:
                if r.status==200:return
        except OSError:pass
        time.sleep(2)
    raise RuntimeError('Service not ready: '+url)
run(sys.executable,'scripts/setup.py')
run('docker','compose','up','-d','db','mailpit','n8n')
e=env_values();ready('http://127.0.0.1:'+e.get('N8N_PORT','5678')+'/rest/settings')
run(sys.executable,'scripts/n8n_local.py')
run(sys.executable,'scripts/bootstrap.py')
ready('http://127.0.0.1:'+e.get('ODOO_PORT','8069')+'/web/login')
run(sys.executable,'scripts/sync_workflows.py')
print('Installation complete; secrets remain local.')
