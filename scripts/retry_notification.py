"""Recover one missing internal notification through local Mailpit only; never resends welcome."""
import argparse
from datetime import datetime, timezone
from email.message import EmailMessage
import subprocess
from odoo_client import client
from setup import ROOT

parser=argparse.ArgumentParser()
parser.add_argument('--lead-id',type=int,required=True)
args=parser.parse_args()
crm=client()
lead=crm('read',[[args.lead_id]],{'fields':['contact_name','email_from','partner_name','sd_service','sd_budget',
          'sd_urgent','sd_score','sd_category','sd_breakdown','sd_notification_at']})[0]
if lead['sd_notification_at']:
    print('Notification déjà confirmée : aucun envoi.')
    raise SystemExit(0)
reservation=crm('sd_reserve_delivery',[[args.lead_id], 'notification'])
if not reservation:
    print('Envoi bloque : deja reserve ou ineligible. Reconciliation requise si ambigu.')
    raise SystemExit(0)
message=EmailMessage()
message['From']='SmartDigital <contact@smartdigital.test>'
message['To']='commercial@smartdigital.test'
message['Subject']=f"[{lead['sd_category']}] Nouveau lead SmartDigital — {lead['contact_name']}"
message.set_content('\n'.join(f'{key} : {lead[key]}' for key in ['contact_name','email_from','partner_name','sd_service',
    'sd_budget','sd_urgent','sd_score','sd_category','sd_breakdown'])+
    f"\nFiche : http://localhost:8069/web#id={args.lead_id}&model=crm.lead&view_type=form")
# Run SMTP inside the project network; SMTP is deliberately not published on the host.
source="import smtplib\nwith smtplib.SMTP('mailpit',1025,timeout=10) as smtp:\n    smtp.sendmail('contact@smartdigital.test',['commercial@smartdigital.test'],"+repr(message.as_bytes())+")\n"
try:
    subprocess.run(['docker','compose','exec','-T','odoo','python3','-'],cwd=ROOT,input=source,text=True,check=True)
except subprocess.CalledProcessError:
    crm('sd_finish_delivery',[[args.lead_id],reservation,'unknown'])
    raise
crm('sd_finish_delivery',[[args.lead_id],reservation,'sent'])
print('Notification confirmee.')
