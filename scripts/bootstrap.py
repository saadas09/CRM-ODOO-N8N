"""Initialize only this Compose project. Rerunnable; preserves existing records."""
import json
import subprocess
from pathlib import Path
from setup import ROOT, env_values


def run(*args, input=None):
    subprocess.run(['docker', 'compose', *args], cwd=ROOT, input=input, text=True, check=True)


if __name__ == '__main__':
    env = env_values()
    run('up', '-d', 'db', 'mailpit', 'n8n')
    run('run', '--rm', 'odoo', 'odoo', '-d', 'smartdigital', '-i', 'smartdigital', '-u', 'smartdigital',
        '--without-demo=all', '--stop-after-init', '--http-port=8079')
    source = "passwords = " + repr({k:v for k,v in env.items() if k.startswith('ODOO_')}) + '\n'
    source += """
admin = env.ref('base.user_admin')
admin.write({'login':'admin', 'password':passwords['ODOO_ADMIN_PASSWORD']})
group = env.ref('smartdigital.group_n8n')
users = env['res.users'].with_context(active_test=False)
tech = users.search([('login','=','n8n@smartdigital.test')],limit=1)
vals = {'name':'Automatisation n8n', 'login':'n8n@smartdigital.test',
        'password':passwords['ODOO_TECH_PASSWORD'],
        'groups_id':[(6,0,[env.ref('base.group_user').id,group.id])]}
tech.write(vals) if tech else users.create(vals)
env['ir.config_parameter'].sudo().set_param('web.base.url','http://localhost:8069')
env.cr.commit()
print('Utilisateur technique et administrateur configurés.')
"""
    run('run', '--rm', '-T', 'odoo', 'odoo', 'shell', '-d', 'smartdigital', '--no-http', input=source)
    run('up', '-d', 'odoo')
    run('exec', '-T', 'n8n', 'n8n', 'import:credentials', '--input=/project/local/credentials.json')
    for filename in ['workflow_n8n_odoo.json','workflow_n8n_odoo_demo.json']:
        run('exec', '-T', 'n8n', 'n8n', 'import:workflow', '--input=/project/workflows/' + filename)
    print('Initialisation terminée. Créer le compte propriétaire n8n et publier la copie de démonstration.')
