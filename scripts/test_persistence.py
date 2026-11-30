"""Prepare a separate 2-minute Wait test. Never changes the delivered 1-minute/3-day workflows."""
import json
import subprocess
import sys
import time
import urllib.parse
from n8n_local import session
from setup import ROOT, env_values

for attempt in range(120):
    try:
        api = session();break
    except OSError:
        time.sleep(2)
else:
    raise RuntimeError('n8n not ready')
local = ROOT / '.local/persistence.json'
if len(sys.argv) == 1 or sys.argv[1] == 'prepare':
    workflow = json.loads((ROOT/'workflows/workflow_n8n_odoo_demo.json').read_text(encoding='utf-8'))
    workflow.pop('id')
    workflow['settings']['saveDataSuccessExecution'] = 'all'
    workflow['settings']['saveDataErrorExecution'] = 'all'
    workflow['name'] = 'Validation isolée — persistance 2 minutes'
    for node in workflow['nodes']:
        if node['type'].endswith('.formTrigger'):
            node['parameters']['path'] = 'smartdigital-persistence'
            node['webhookId'] = 'smartdigital-persistence'
        if node['type'].endswith('.wait'):
            node['parameters']['amount'] = 2
            node['webhookId'] = 'smartdigital-persistence-wait'
    saved = api('/rest/workflows',workflow,'POST')['data']
    ident = saved['id']
    local.write_text(json.dumps({'workflow_id':ident}))
    api('/rest/workflows/'+ident+'/activate',{'versionId':saved['versionId']},'POST')
    from form_test import submit
    submit('smartdigital-persistence', 'Test Persistance', 'persistence@example.test')
    for attempt in range(20):
        data = api('/rest/executions?filter='+urllib.parse.quote(json.dumps({'workflowId':ident})))['data']
        if data['results'] and data['results'][0]['status'] == 'waiting':
            break
        time.sleep(1)
    assert data['results'][0]['status'] == 'waiting',data
    (ROOT/'.local/persistence_avant.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    subprocess.run(['docker','compose','restart','n8n'],cwd=ROOT,check=True)
    print('Exécution persistée en état waiting, puis conteneur n8n redémarré.')
else:
    ident=json.loads(local.read_text())['workflow_id']
    data=api('/rest/executions?filter='+urllib.parse.quote(json.dumps({'workflowId':ident})))['data']
    (ROOT/'.local/persistence_apres.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print([(r['id'],r['status']) for r in data['results']])
    assert data['results'] and data['results'][0]['status']=='success', 'Persistence not yet successful'
    if data['results'][0]['status']=='success':
        api('/rest/workflows/'+ident+'/deactivate',{},'POST')
        print('Reprise terminée, workflow de validation désactivé.')
