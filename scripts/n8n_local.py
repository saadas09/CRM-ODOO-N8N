"""Local n8n owner setup/login. Password is persisted only in ignored .local/."""
import http.cookiejar
import json
import secrets
import urllib.request
from setup import ROOT, env_values

BASE = 'http://127.0.0.1:' + env_values().get('N8N_PORT', '5678')


def session():
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    def call(path, data=None, method=None):
        request = urllib.request.Request(BASE + path,
            data=json.dumps(data).encode() if data is not None else None,
            headers={'Content-Type':'application/json'}, method=method)
        with opener.open(request, timeout=30) as response:
            return json.load(response)
    path = ROOT / '.local/n8n-owner.json'
    if not path.exists():
        path.write_text(json.dumps({'email':'admin@smartdigital.test', 'firstName':'Smart', 'lastName':'Digital',
                                   'password':'Sd9!' + secrets.token_hex(16)}))
    owner = json.loads(path.read_text())
    settings = call('/rest/settings')['data']
    if settings.get('userManagement', {}).get('showSetupOnFirstLoad'):
        call('/rest/owner/setup', owner, 'POST')
    else:
        call('/rest/login', {'emailOrLdapLoginId':owner['email'], 'password':owner['password']}, 'POST')
    call.cookies = jar
    return call


if __name__ == '__main__':
    call = session()
    print('Compte n8n local prêt ; accès conservé dans .local/n8n-owner.json.')
    print(json.dumps(call('/rest/workflows'), ensure_ascii=False)[:300])
