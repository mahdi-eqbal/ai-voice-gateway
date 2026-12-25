"""In-memory checks, no DNS or real tokens."""
from unittest.mock import patch
from fastapi.testclient import TestClient
import httpx
from private_portal import build
from guest_edge import app, HOST, PROPOSED_HOST
base='https://'+PROPOSED_HOST
async def check(token):
    return token=='fixture'
seen=[]
async def upstream(self,method,url,**kw):
    seen.append((method,url,kw['headers']))
    return httpx.Response(200,content=b'fixture')
auth={'Cf-Access-Jwt-Assertion':'fixture','Cookie':'private=fixture'}
with patch.object(httpx.AsyncClient,'request',upstream):
    assert TestClient(build(),base_url=base).get('/fenmere/guest',headers=auth).status_code==403
    with TestClient(build(check),base_url=base) as c:
        assert c.get('/fenmere/guest').status_code==403
        assert c.get('/fenmere/guest',headers={'Cf-Access-Jwt-Assertion':'bad'}).status_code==403
        for path in ['/guest','/guest/request','/fenmere/portal-ready','/fenmere/v1/queue','/fenmere%2Fguest','/other/','/portal-ready','/v1/dashboard','/v1/queue']:
            assert c.get(path,headers=auth).status_code==404
        h={**auth,'X-Demo-Token':'a'*43,'Content-Type':'application/json'}
        assert c.post('/fenmere/guest/request',headers={**h,'Origin':'http://'+HOST},content=b'{}').status_code==403
        assert c.get('/',headers=auth).status_code==200
        assert c.get('/').status_code==403
        assert not seen
        assert c.get('/fenmere/guest',headers=auth).status_code==200
        assert c.post('/fenmere/guest/request',headers={**h,'Origin':base},content=b'{}').status_code==200
        assert seen[-1][2]=={'X-Demo-Token':'a'*43,'Content-Type':'application/json'}
        assert seen[0][2]=={}
    assert TestClient(app,base_url='http://'+HOST).get('/fenmere/guest').status_code==200
    assert TestClient(app,base_url=base).get('/fenmere/guest').status_code==403
print('PASS local vs private origin, closed default, mock Access, desk exclusion and header privacy')
import time, jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from private_portal import access_verifier
key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
pub=jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(),as_dict=True)
pub.update(kid='test',alg='RS256')
verify=access_verifier('fixture','b'*64,dict(keys=[pub]))
now=int(time.time())
claims=dict(iss='https://fixture.cloudflareaccess.com',aud=['b'*64],iat=now,exp=now+120,sub='fixture',type='app')
with patch.object(httpx.AsyncClient,'request',upstream),TestClient(build(verify),base_url=base) as c:
    for override in [{},{'aud':['a'*64]},{'iss':'https://other.invalid'},{'exp':now-20},{'type':'org'}]:
        token=jwt.encode({**claims,**override},key,algorithm='RS256',headers={'kid':'test'})
        assert c.get('/fenmere/guest',headers={'Cf-Access-Jwt-Assertion':token}).status_code==(403 if override else 200)
print('PASS ephemeral Access signature, issuer, application audience, type and expiry')

# Validate the deployment factory and real guest assets without DNS or external traffic.
import json, os, tempfile
from pathlib import Path
from private_portal import configured_app
if os.environ.get('FENMERE_CHECK_LOCAL_ASSETS') != '1':
    raise SystemExit(0)
with tempfile.TemporaryDirectory() as folder:
    file=Path(folder)/'keys.json'
    file.write_text(json.dumps({'keys':[pub]}))
    with patch.dict(os.environ,dict(FENMERE_ACCESS_TEAM='fixture', FENMERE_ACCESS_AUD='b'*64, FENMERE_ACCESS_JWKS=str(file))):
        signed=jwt.encode(claims,key,algorithm='RS256',headers={'kid':'test'})
        with TestClient(configured_app(),base_url=base,headers={'Cf-Access-Jwt-Assertion':signed}) as client:
            assert 'Open Fenmere' in client.get('/').text
            assert client.get('/fenmere',follow_redirects=False).headers['location']=='/fenmere/'
            assert 'Request a quotation' in client.get('/fenmere/').text
            for asset in ['guest.css','guest.js','live.js','capture.js','wav.js']:
                assert client.get('/fenmere/'+asset).status_code==200,asset
            assert client.get('/fenmere/guest/request').status_code==403
print('PASS private catalogue, mounted guest assets and invitation boundary')

