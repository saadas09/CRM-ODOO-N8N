"""Isolated real-service gates; no automatic retry of ambiguous SMTP."""
import json, subprocess, time, urllib.parse, urllib.request, socket, sys
socket.setdefaulttimeout(20)
from n8n_local import session
from odoo_client import client
from setup import ROOT, env_values
from form_test import submit
api=session(); crm=client(); unknown_only='--unknown-only' in sys.argv; smtp_only='--smtp-only' in sys.argv or unknown_only; results=json.loads((ROOT/'.local/robustness-summary.json').read_text()) if smtp_only else []; batch=str(int(time.time()))
def wait(fn, timeout=100):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        try:
            value=fn()
            if value:return value
        except OSError:pass
        time.sleep(1)
    raise AssertionError('Gate timed out')
def docker(*args):subprocess.run(['docker','compose',*args],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
w=json.loads((ROOT/'workflows/workflow_n8n_odoo_demo.json').read_text(encoding='utf-8'));w.pop('id');w['name']='Isolated fault gates';w['settings']['saveDataSuccessExecution']='all';w['settings']['saveDataErrorExecution']='all'
for n in w['nodes']:
    if n['type'].endswith('.formTrigger'):n['parameters']['path']='sd-gates-'+batch;n['webhookId']='sd-gates-'+batch
    if n['type'].endswith('.wait'):n['parameters']={'amount':20,'unit':'seconds'}
saved=api('/rest/workflows',w,'POST')['data']; wid=saved['id'];api('/rest/workflows/'+wid+'/activate',{'versionId':saved['versionId']},'POST')
def executions():return api('/rest/executions?filter='+urllib.parse.quote(json.dumps({'workflowId':wid})))['data']['results']
def rows(name):return crm('search_read',[[['email_from','=',name+'-'+batch+'@example.test']]],{'fields':['sd_welcome_at','sd_followup_at','sd_submission_id'],'context':{'active_test':False}})
def submit_gate(name):
    submit('sd-gates-'+batch,name,name+'-'+batch+'@example.test')

def launch(name):
    submit_gate(name)
    return wait(lambda:rows(name) and rows(name)[0]['sd_welcome_at'] and rows(name)[0])
try:
    if not smtp_only:
        for name,values in [('sd-opposition',{'sd_opt_out':True}),('sd-archive',{'active':False}),('sd-closed',{'probability':100})]:
            row=launch(name);client(admin=True)('write',[[row['id']],values]);eid=executions()[0]['id']
            wait(lambda:any(e['id']==eid and e['status']=='success' for e in executions()))
            assert not rows(name)[0]['sd_followup_at'];results.append({'gate':name,'passed':True})
        row=launch('sd-crm-deadline');eid=executions()[0]['id'];docker('stop','odoo')
        try:wait(lambda:any(e['id']==eid and e['status']=='error' for e in executions()))
        finally:docker('start','odoo')
        wait(lambda:client()('search_count',[[]])>=0)
        assert not rows('sd-crm-deadline')[0]['sd_followup_at'];results.append({'gate':'CRM unreadable at deadline blocks send','passed':True})
    if not unknown_only:
        docker('stop','mailpit')
        try:
            submit_gate('sd-smtp-down')
            row=wait(lambda:rows('sd-smtp-down') and rows('sd-smtp-down')[0]);eid=executions()[0]['id']
            wait(lambda:any(e['id']==eid and e['status'] in ('success','error') for e in executions()),timeout=180)
            row=rows('sd-smtp-down')[0]
        finally:docker('start','mailpit')
        assert not row['sd_welcome_at'];assert crm('sd_reserve_delivery',[[row['id']],'welcome']) is False
        results.append({'gate':'SMTP failure remains blocked without automatic resend','passed':True})
    # Reconcile an accepted message with intentionally unknown outcome using Mailpit.
    rowid=crm('create',[{'name':'Fictional ambiguity','sd_submission_id':'sd-unknown-fixture-'+batch}]);rid=crm('sd_reserve_delivery',[[rowid],'welcome'])
    code="import smtplib; from email.message import EmailMessage; m=EmailMessage(); m['To']='sd-unknown@example.test'; m['From']='sender@example.test'; m['Subject']='SD ambiguity fixture'; m.set_content('Fictional reconciliation'); s=smtplib.SMTP('mailpit',1025); s.send_message(m); s.quit()"
    subprocess.run(['docker','compose','exec','-T','odoo','python3','-c',code],cwd=ROOT,check=True)
    crm('sd_finish_delivery',[[rowid],rid,'unknown']);assert crm('sd_reserve_delivery',[[rowid],'welcome']) is False
    messages=json.load(urllib.request.urlopen('http://127.0.0.1:'+env_values().get('MAILPIT_PORT','8025')+'/api/v1/messages'))['messages']
    assert any(any(t['Address']=='sd-unknown@example.test' for t in (m.get('To') or [])) for m in messages)
    results.append({'gate':'unknown accepted SMTP reconciled in Mailpit, still blocked','passed':True})
finally:
    docker('start','mailpit','odoo');api('/rest/workflows/'+wid+'/deactivate',{},'POST')
    (ROOT/'.local/robustness-summary.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
