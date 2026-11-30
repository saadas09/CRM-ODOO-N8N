import json,sys,xmlrpc.client
sys.path.insert(0,'scripts')
from setup import env_values,ROOT
from odoo_client import client
c=client();r=c('create',[{'name':'Fictional rights fixture','sd_submission_id':'rights-final-fixture'}]);c('write',[[r],{'sd_score':42}]);assert c('read',[[r],['sd_score']])[0]['sd_score']==42
try:c('unlink',[[r]])
except xmlrpc.client.Fault:pass
else:raise AssertionError('Deletion allowed')
e=env_values();url='http://127.0.0.1:'+e['ODOO_PORT'];uid=xmlrpc.client.ServerProxy(url+'/xmlrpc/2/common').authenticate('smartdigital','n8n@smartdigital.test',e['ODOO_TECH_PASSWORD'],{})
try:xmlrpc.client.ServerProxy(url+'/xmlrpc/2/object').execute_kw('smartdigital',uid,e['ODOO_TECH_PASSWORD'],'ir.config_parameter','set_param',['fixture','denied'])
except xmlrpc.client.Fault:pass
else:raise AssertionError('Administration allowed')
summary={'create_read_write':True,'delete_denied':True,'administration_denied':True};(ROOT/'.local/rights-summary.json').write_text(json.dumps(summary));print(summary)
