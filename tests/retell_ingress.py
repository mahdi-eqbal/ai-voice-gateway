from fastapi.testclient import TestClient
import hmac,json,time,secrets
from check import api
from src.retell_ingress import receiver
from pathlib import Path
key=secrets.token_bytes(32)
seen=[]
def enqueue(event):
    seen.append(event)
    return api('turn',event)

app=receiver(key,'agent_test',lambda sku:api('search_product?sku='+sku),enqueue)
payload=dict(name='request_rfq_review',args=dict(sku='F15',quantity=50,unit='each'),
             call=dict(agent_id='agent_test',call_id='call_local_rfq_a',call_type='web_call',
                       transcript='PRIVATE_PLACEHOLDER'))
def send(body,delta=0,tamper=False):
    data=json.dumps(body).encode()
    stamp=str(time.time_ns()//1000000+delta)
    mac=hmac.digest(key,data+stamp.encode(),'sha256').hex()
    return client.post('/retell/v1/review',content=data+(b' ' if tamper else b''),
        headers={'content-type':'application/json','x-retell-signature':f'v={stamp},d={mac}'})
with TestClient(app) as client:
    assert send(payload,tamper=True).status_code==403
    for delta in [-310000,310000]:
        assert send(payload,delta).status_code==403
    assert send(dict(payload,call=dict(payload['call'],agent_id='foreign'))).status_code==403
    assert send(dict(payload,name='approve')).status_code==422
    assert send(dict(payload,args=dict(payload['args'],confirmed=True))).status_code==422
    assert send(dict(payload,other='x'*66000)).status_code==413
    assert not seen
    first=send(payload)
    assert first.status_code==200 and first.json()==dict(review_requested=True,order_placed=False,confirmed=False)
    assert send(payload).json()==first.json()
    assert len(seen)==2 and seen[0]==seen[1] and 'PRIVATE_PLACEHOLDER' not in str(seen)
    ticket=seen[0]['ticket']
    state=api('status/'+ticket)
    assert state['rev']==1 and state['status']=='callback' and state in api('queue',role='desk')
    report=dict(mode='FIXTURE signed ASGI to LOCAL_LIVE Gateway and PostgreSQL',
                rejected_before_gateway=7,requests=2,persisted_revisions=1,
                desk_visible=True,transcript_forwarded=False,public_endpoint=False,p02_sent=False)
    Path('evidence/retell-ingress.json').write_text(json.dumps(report,indent=2))
    print(report)
