"""Install generated definitions in n8n without rewriting the versioned source exports."""
import json
from n8n_local import session
from setup import ROOT

api = session()
for filename in ['workflow_n8n_odoo.json','workflow_n8n_odoo_demo.json']:
    workflow = json.loads((ROOT / 'workflows' / filename).read_text(encoding='utf-8'))
    ident = workflow['id']
    old = api('/rest/workflows/' + ident)['data']
    saved = api('/rest/workflows/' + ident, {**{k:workflow[k] for k in ['name','nodes','connections','settings']},
                                              'versionId':old['versionId']}, 'PATCH')['data']
    if ident == 'smartdigital-demo':
        api('/rest/workflows/' + ident + '/activate', {'versionId':saved['versionId']}, 'POST')
    exported = api('/rest/workflows/' + ident)['data']
    clean = {k: exported[k] for k in ['id', 'name', 'nodes', 'connections', 'settings']}
    clean.update(active=False, pinData={})
    snapshot = ROOT / '.local' / ('installed_' + filename)
    snapshot.parent.mkdir(exist_ok=True)
    snapshot.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding='utf-8')
    print(ident + ' : installé ; copie de contrôle dans .local, source conservée.')
