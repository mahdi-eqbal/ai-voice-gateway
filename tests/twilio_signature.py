"""Twilio form validation regression. No external traffic or delivery."""
import sys,secrets
from pathlib import Path
from urllib.parse import urlencode
sys.path[:0]=[str(Path(p).resolve()) for p in ('.','runtime/twilio-deps','runtime/retell-desktop-deps','runtime/p02-deps','runtime/monitor-deps')]
from twilio_trial import make_app, RequestValidator, FormData
from fastapi.testclient import TestClient
token=secrets.token_hex(16)
origin='https://test.invalid'
base='/voice/test'
route=base+'/0'
fields=list(dict(From='+12025550101',To='+12025550102',Direction='outbound-api',CallSid='CA'+'a'*32).items())
client=TestClient(make_app(origin,base,token,'+12025550102','+12025550101',None,outbound=True))
def check(parts,expected,mode='',change=False):
    headers={'Content-Type':'application/x-www-form-urlencoded'}
    if mode!='missing':
        if mode: headers['X-Twilio-Webhooks-Signature-Settings']='algorithm='+mode
        headers['X-Twilio-Signature']=RequestValidator(token).compute_signature(origin+route,FormData(parts),algorithm=mode or None)
    response=client.post(route,content=urlencode(parts)+('&extra=1' if change else ''),headers=headers)
    assert response.status_code==expected
check(fields,403,'missing')
check(fields,403,change=True)
check(fields+[fields[0]],403)
check(fields+[('other','a'),('other','b'),('blank','')],200)
check(fields,200,'HMAC_SHA256')
check(fields,200)
print('PASS 6 signature cases')
from contextlib import redirect_stdout
from io import StringIO
for values,reason in [
    ([], 'Signature header absent'),
    ([''], 'Signature header empty'),
    (['a','b'], 'Multiple signature values'),
    (['a,b'], 'Multiple signature values'),
    (['a'], 'Multiple signature settings headers'),
]:
    h=[('Content-Type','application/x-www-form-urlencoded')]
    h.extend(('X-Twilio-Signature',v) for v in values)
    if values==['a']:
        h.extend([('X-Twilio-Webhooks-Signature-Settings','algorithm=HMAC_SHA1')]*2)
    with redirect_stdout(StringIO()) as log:
        response=client.post(route,content=urlencode(fields),headers=h)
    assert response.status_code==403 and reason in log.getvalue(),reason
print('PASS 5 header diagnostics')
