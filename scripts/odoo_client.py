"""Small local test helper; uses real Odoo XML-RPC, no mocked CRM."""
import xmlrpc.client
from setup import env_values


def client(admin=False):
    password = env_values()['ODOO_ADMIN_PASSWORD' if admin else 'ODOO_TECH_PASSWORD']
    db = 'smartdigital'
    uid = xmlrpc.client.ServerProxy('http://127.0.0.1:' + env_values().get('ODOO_PORT','8069') + '/xmlrpc/2/common').authenticate(db, 'admin' if admin else 'n8n@smartdigital.test', password, {})
    if not uid:
        raise RuntimeError('Authentification Odoo refusée')
    proxy = xmlrpc.client.ServerProxy('http://127.0.0.1:' + env_values().get('ODOO_PORT','8069') + '/xmlrpc/2/object', allow_none=True)
    def call(method, args, kwargs=None):
        return proxy.execute_kw(db, uid, password, 'crm.lead', method, args, kwargs or {})
    return call
