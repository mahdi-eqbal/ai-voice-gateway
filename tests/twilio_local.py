import sys, uuid, secrets
from pathlib import Path
from xml.etree import ElementTree
sys.path[:0]=[str(Path(p).resolve()) for p in ('.','runtime/twilio-deps','runtime/retell-desktop-deps','runtime/p02-deps','runtime/monitor-deps')]
from twilio_trial import make_app,deliver,RequestValidator
from fastapi.testclient import TestClient
base='https://example.invalid'
token=secrets.token_hex(16)
signer=RequestValidator(token)
sent=[]
data=dict(From='+12025550101',To='+12025550102',Direction='inbound',CallSid='CA'+'a'*32)
def post(n,text='',bad=False,**kw):
    url='/voice/'+str(n)
    form={**data,**kw}
    if n: form['SpeechResult']=text
    sig=signer.compute_signature(base+url,form)
    return client.post(url,data=form,headers={'X-Twilio-Signature':'bad' if bad else sig})
for final in ('cancel','yes please send it for operator review'):
    client=TestClient(make_app(base,'/voice',token,data['From'],data['To'],lambda:sent.append(True)))
    assert post(0,bad=True).status_code==post(0,From='+12025550103').status_code==post(3).status_code==403
    for n,text in enumerate(['','Filter 15.','15 each','Change quantity to fifty each.',final]):
        res=post(n,text)
        assert res.status_code==200 and post(n,text).content==res.content
        if n<4:
            assert not sent
            assert ElementTree.fromstring(res.content).find('Gather').get('action')==base+'/voice/'+str(n+1)
    if final=='cancel': assert not sent
assert sent==[True]
print('PASS signed flow, cancel, replay, caller, sequence')
deliver(uuid.uuid5(uuid.NAMESPACE_URL,'fenmere:twilio:local:v1'),'twilio-local')
