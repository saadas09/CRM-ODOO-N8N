"""Separate J+3 workflow profile in the dedicated acceptance stack."""
import datetime,json,subprocess,sys,time,urllib.parse
from setup import ROOT
from n8n_local import session
state=ROOT/'.local/j3-observation.json'
if len(sys.argv)>1 and sys.argv[1]=='collect':
    record=json.loads(state.read_text());now=datetime.datetime.now(datetime.timezone.utc)
    if now<datetime.datetime.fromisoformat(record['collect_after']):
        print('Observation J+3 en cours; collect after '+record['collect_after']);raise SystemExit(0)
    subprocess.run([sys.executable,'tests/integration/acceptance.py','--batch',record['batch'],'--j3','--collect'],cwd=ROOT,check=True)
else:
    if state.exists():raise RuntimeError('Observation exists; use collect, do not restart the batch')
    api=session();w=api('/rest/workflows/smartdigital-final')['data']
    api('/rest/workflows/smartdigital-final/activate',{'versionId':w['versionId']},'POST')
    batch='saad-j3-001';start=datetime.datetime.now(datetime.timezone.utc)
    subprocess.run([sys.executable,'tests/integration/acceptance.py','--batch',batch,'--j3'],cwd=ROOT,check=True)
    # Count 72 hours from the end of submissions, not from the first.
    query=urllib.parse.quote(json.dumps({'workflowId':'smartdigital-final'}))
    for attempt in range(120):
        rows=api('/rest/executions?filter='+query)['data']['results']
        waiting=[r for r in rows if r['status']=='waiting' and r.get('waitTill')]
        if len(waiting)==5:break
        time.sleep(1)
    else:raise RuntimeError('Expected five durable J3 waits; inspect before resubmitting')
    after=datetime.datetime.fromisoformat(max(r['waitTill'] for r in waiting))
    state.write_text(json.dumps({'batch':batch,'started_at':start.isoformat(),'collect_after':after.isoformat()},indent=2))
    print('Observation J+3 en cours; collect after '+after.isoformat())
