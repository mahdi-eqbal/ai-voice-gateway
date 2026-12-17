from fastapi.testclient import TestClient
from src.retell_edge import Edge,OneReview,PATH,RETELL_IP,build
from src.retell_ingress import receiver
import time,json,hmac,secrets

key=secrets.token_bytes(32)
sent=[]
def lookup(sku):
    return dict(sku=sku,name='filter fifteen',unit='each')
def push(evt):
    sent.append(evt)
    return dict(ticket=evt['ticket'],status='callback')
edge=Edge(receiver(key,'agent_test',lookup,OneReview(push)))
client=TestClient(edge)
def request(call='call_a',ip=RETELL_IP,path=PATH,qty=50):
    body=json.dumps(dict(name='request_rfq_review',call=dict(call_id=call,agent_id='agent_test',call_type='web_call'),
                         args=dict(sku='F15',quantity=qty,unit='each'))).encode()
    stamp=str(time.time_ns()//1000000)
    mac=hmac.digest(key,body+stamp.encode(),'sha256').hex()
    return client.post(path,content=body,headers={'cf-connecting-ip':ip,
        'content-type':'application/json','x-retell-signature':f'v={stamp},d={mac}'}).status_code
for path in ('/','/docs','/v1/queue','/v1/turn',PATH+'?debug=1',PATH+'/'):
    assert request(path=path)==404
assert client.get(PATH).status_code==404
assert request(ip='192.0.2.1')==404
assert not sent
assert request()==request()==200
assert request(call='call_b')==503 and request(qty=15)==503
for _ in range(6):assert request()==200
assert request()==429 and len(sent)==1
edge.end=0
assert request()==404
real=TestClient(build(key,'agent_test'))
assert real.get('/v1/queue').status_code==404
assert real.post(PATH,headers={'cf-connecting-ip':RETELL_IP,'content-type':'application/json'},content=b'{}').status_code==403
print('PASS: isolated route, source, signature, TTL, rate, one review, real catalog')

