"""Real form acceptance. Install Playwright and Chromium; outputs contain counts only."""
import csv,json,sys,time,uuid,urllib.request,argparse,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from setup import ROOT,env_values
from odoo_client import client
from playwright.sync_api import sync_playwright

def wait(fn,timeout=160):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        value=fn()
        if value:return value
        time.sleep(1)
    raise AssertionError('Acceptance deadline exceeded')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--batch',default='accept-'+uuid.uuid4().hex[:10])
    parser.add_argument('--collect',action='store_true')
    parser.add_argument('--j3',action='store_true')
    args=parser.parse_args()
    assert all(c.isalnum() or c=='-' for c in args.batch)
    config=env_values();crm=client()
    profiles=list(csv.DictReader((ROOT/'tests/leads_test.csv').open(encoding='utf-8')))
    addresses=[args.batch+'-'+r['full_name'].lower()+'@example.test' for r in profiles]
    def records():return crm('search_read',[[['email_from','in',addresses]]],{'fields':['email_from','sd_score','sd_welcome_at','sd_notification_at','sd_followup_at','sd_handled','sd_submission_id'],'context':{'active_test':False}})
    if not args.collect:
        assert not records(),'Batch already exists; use --collect'
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True, executable_path=__import__('os').environ.get('SD_CHROMIUM') or None)
            page=browser.new_page()
            for r,email in zip(profiles,addresses):
                path='smartdigital' if args.j3 else 'smartdigital-demo'
                page.goto('http://127.0.0.1:'+config.get('N8N_PORT','5678')+'/form/'+path)
                page.get_by_role('textbox',name='Nom complet *',exact=True).fill(r['full_name'])
                page.get_by_role('textbox',name='E-mail *',exact=True).fill(email)
                page.get_by_role('textbox',name='Entreprise',exact=True).fill(r['company'])
                page.get_by_role('combobox',name='Service demandé *',exact=True).select_option(label=r['service'])
                page.get_by_role('spinbutton').fill(r['budget_mad'])
                page.get_by_role('combobox',name='Urgence *',exact=True).select_option(label=r['urgency'])
                page.get_by_role('button',name='Envoyer ma demande').click()
                row=wait(lambda: next((x for x in records() if x['email_from']==email),None),45)
                if r['full_name']=='Sara':crm('write',[[row['id']],{'sd_handled':True}])
            browser.close()
        (ROOT/'.local/last-batch.json').write_text(json.dumps({'batch':args.batch,'j3':args.j3}))
    if args.j3 and not args.collect:
        print('J+3 started; batch='+args.batch+'; collect after 72 hours');return
    rows=wait(lambda: (r if len(r)==5 and sum(bool(x['sd_followup_at']) for x in r)==4 else None) if (r:=records()) else None)
    by_email={r['email_from']:r for r in rows}
    assert [by_email[e]['sd_score'] for e in addresses]==[100,70,30,30,80]
    assert sum(bool(r['sd_welcome_at']) for r in rows)==5
    assert sum(bool(r['sd_notification_at']) for r in rows)==5
    assert not by_email[addresses[1]]['sd_followup_at']
    messages=json.load(urllib.request.urlopen('http://127.0.0.1:'+config.get('MAILPIT_PORT','8025')+'/api/v1/messages?limit=1000'))['messages']
    matched=[]
    for m in messages:
        detail=json.load(urllib.request.urlopen('http://127.0.0.1:'+config.get('MAILPIT_PORT','8025')+'/api/v1/message/'+m['ID']))
        if any(e in detail.get('Text','') or any(t.get('Address')==e for t in detail.get('To',[])) for e in addresses):matched.append(detail)
    assert len(matched)==14,('Mail count',len(matched))
    sara=[m for m in matched if any(t.get('Address')==addresses[1] for t in m.get('To',[]))]
    assert len(sara)==1
    # Same submission must return the existing lead without another record.
    for row in rows:
        assert crm('create',[{'name':'Retry','type':'lead','sd_submission_id':row['sd_submission_id']}])==row['id']
    assert len(records())==5
    for row in rows:
        for kind in ('welcome','notification','followup'):
            assert crm('sd_reserve_delivery',[[row['id']],kind]) is False
    summary={'batch':args.batch,'leads':5,'scores':[100,70,30,30,80],'welcome':5,'notification':5,'followup':4,'sara_followup':0,'mailpit_messages':14,'duplicate_retry':'passed','human_time':'non mesure','mode':'real J+3' if args.j3 else 'demo 1 minute'}
    (ROOT/'.local/acceptance-summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary))
if __name__=='__main__':main()
