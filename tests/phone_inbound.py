"""Dedicated synthetic phone contract. No listener or production secrets."""
import sys, time, hmac, json, secrets
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import clean_fixture as fixture

def exercise():
    sys.path.append(str(fixture.ROOT))
    from fastapi.testclient import TestClient
    from src.retell_ingress import receiver
    import lab, gateway
    key=secrets.token_bytes(32)
    dest='+447700900123'
    def lookup(sku):
        return dict(sku=sku,name=gateway.catalog[sku],unit='each')
    def enqueue(data):
        with lab.connect() as db:
            return gateway.apply_turn(gateway.Turn(**data),'caller',db)
    args=(key,'agent_lab',lookup,enqueue)
    with TestClient(receiver(*args,inbound_number=dest)) as phone, TestClient(receiver(*args)) as web:
        def post(client=phone,qty=50,secret=key,**changes):
            call=dict(call_id='call_lab',agent_id='agent_lab',call_type='phone_call',
                      direction='inbound',to_number=dest,from_number='PRIVATE_FIXTURE')
            call.update(changes)
            raw=json.dumps(dict(call=call,name='request_rfq_review',args=dict(sku='F15',quantity=qty,unit='each'))).encode()
            t=str(time.time_ns()//1000000)
            sig=hmac.digest(secret,raw+t.encode(),'sha256').hex()
            return client.post('/retell/v1/review',content=raw,headers={'content-type':'application/json','x-retell-signature':f'v={t},d={sig}'})
        assert post(web).status_code==422
        assert post(direction='outbound').status_code==422
        assert post(agent_id='other').status_code==403
        assert post(to_number='+447700900124').status_code==403
        assert post(secret=b'wrong').status_code==403
        assert post(call_type='web_call').status_code==422
        for _ in range(2):
            r=post()
            assert r.json()==dict(review_requested=True,order_placed=False,confirmed=False),r.text
        assert post(qty=15).status_code!=200
        with lab.connect() as db:
            rows=db.execute('select result from events_v1').fetchall()
            assert len(rows)==1 and rows[0][0]['status']=='callback'
            assert 'F15 x 50' in str(rows) and 'PRIVATE_FIXTURE' not in str(rows)
        print('PASS signed inbound, role and destination, replay, conflict, private fields, one callback')
if __name__=='__main__':
    fixture.main(exercise)
