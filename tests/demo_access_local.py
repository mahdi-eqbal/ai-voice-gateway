import hashlib
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from private_portal import build
import demo_access

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

async def identify(token):
    return {'owner':'owner@example.test','guest':'guest@example.test'}.get(token,False)

with tempfile.TemporaryDirectory() as folder, patch.object(demo_access,'ROOT',Path(folder)):
    root=Path(folder)
    (root/'demo-owner.txt').write_text('owner@example.test')
    (root/'demo-guests').mkdir()
    grant=root/'demo-guests'/digest('guest@example.test')
    def allow(seconds):
        grant.write_text(json.dumps(dict(expires=time.time()+seconds,invitation=digest('a'*43))))
    with TestClient(build(identify,demo_access.permitted),base_url='https://demo.gtmflow.co.uk') as client:
        headers={'Cf-Access-Jwt-Assertion':'guest'}
        assert client.get('/',headers={'Cf-Access-Jwt-Assertion':'owner'}).status_code==200
        assert client.get('/fenmere/',headers=headers).status_code==403
        allow(60)
        assert client.get('/fenmere/',headers=headers).status_code==200
        for path in ['/','/other/','/fenmere/v1/queue','/fenmere/guest/request']:
            assert client.get(path,headers=headers).status_code==403
        assert client.get('/fenmere/guest/request',headers={**headers,'X-Demo-Token':'b'*43}).status_code==403
        assert demo_access.permitted('guest@example.test','fenmere/guest/request',['a'*43])
        allow(-1)
        assert client.get('/fenmere/',headers=headers).status_code==403
        allow(60)
        grant.unlink()
        assert client.get('/fenmere/',headers=headers).status_code==403
print('PASS guest isolation, expiration and removal')
