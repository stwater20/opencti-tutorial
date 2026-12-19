#!/usr/bin/env python3
"""Local HTTP/password authentication check. Credentials never leave localhost."""
import json
import http.cookiejar
from pathlib import Path
from urllib import request


class LocalOnly(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("Unexpected redirect during local authentication")


def check(env_file, port=18080):
    if port not in (18080, 18081):
        raise ValueError("Unexpected lab port")
    base = f'http://127.0.0.1:{port}'
    jar = http.cookiejar.CookieJar()
    client = request.build_opener(request.ProxyHandler({}), LocalOnly(), request.HTTPCookieProcessor(jar))
    env = dict(line.split('=', 1) for line in env_file.read_text().splitlines()
               if '=' in line and not line.startswith('#'))
    with client.open(base, timeout=15) as response:
        assert response.status == 200
    print('PASS homepage: HTTP 200')

    def query(q,variables=None):
        req=request.Request(base+'/graphql',data=json.dumps({'query':q,'variables':variables}).encode(),headers={'Content-Type':'application/json'})
        with client.open(req,timeout=30) as response:return json.load(response)
    login=query('mutation Login($input:UserLoginInput!){token(input:$input)}',{'input':{'email':env['OPENCTI_ADMIN_EMAIL'],'password':env['OPENCTI_ADMIN_PASSWORD']}})
    assert not login.get('errors') and len(jar)>0, 'Password login failed or no session cookie'
    print('PASS administrator password authentication: accepted; session value hidden')
    me=query('query { me { name } about { version } }')
    assert not me.get('errors') and me['data']['me']['name']=='admin'
    assert me['data']['about']['version']=='7.261124.0'
    print('PASS authenticated cookie session: admin / 7.261124.0')


if __name__ == '__main__':
    check(Path(__file__).resolve().parent / '.env')
