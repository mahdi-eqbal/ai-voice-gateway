"""Exercise session binding with scripted recognizer results. No microphone or provider."""
import json
from unittest.mock import patch
import gateway as g
from fastapi.testclient import TestClient
c=TestClient(g.app,base_url='http://127.0.0.1:8765')
def voice(turn,suffix=''):
    return c.post('/guest/voice?turn='+str(turn)+suffix,headers={**auth,'content-type':'audio/wav'},content=bytes(8000))
def request(**fields):
    return c.post('/guest/request',headers=auth,json=fields)
def review(turn,q=50):
    return request(action='voice_review',revision=0,sku='F15',quantity=q,turn=turn)
inv=g.invite('desk')
auth={'x-demo-token':inv['link'].split('#')[1]}
try:
    assert review(1).status_code==409
    assert voice(0,'&phase=readback&sku=F15&qty=50').status_code==422
    turns=iter(['filter fifteen','fifteen each','change quantity to fifty each','yes'])
    def worker(mode,raw):
        return b'' if mode=='tts' else json.dumps(dict(heard=next(turns)))
    with patch.object(g,'worker',worker):
        for i,step in enumerate(['quantity','readback','readback','review']):
            r=voice(i)
            assert r.status_code==200 and r.json()['phase']==step and r.json()['turn']==i+1
            if i==2:
                assert voice(2).status_code==409
                assert review(3).status_code==409
    assert review(3).status_code==409 and review(4,15).status_code==409
    assert review(4).json()['status']=='callback'
    assert review(4).status_code==409
    assert request(action='cancel',revision=1).json()['status']=='cancelled'
finally:
    g.revoke_invitation(inv['invitation'],'desk')
inv=g.invite('desk')
auth={'x-demo-token':inv['link'].split('#')[1]}
def revoke_during_decode(mode,raw):
    if mode=='tts':return b''
    g.revoke_invitation(inv['invitation'],'desk')
    return '{"heard":"filter fifteen"}'
try:
    with patch.object(g,'worker',revoke_during_decode):
        assert voice(0).status_code==403
finally:
    g.revoke_invitation(inv['invitation'],'desk')
print('PASS server-bound readback, superseded quantity, duplicate, revocation in flight')

