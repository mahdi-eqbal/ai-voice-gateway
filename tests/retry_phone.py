from phone import app,pack,unpack
from fastapi.testclient import TestClient
from src.voice import speak
import time,io,wave
c=TestClient(app,base_url='http://127.0.0.1:8771')
slots={'sku':'F15','quantity':50,'unit':'each'}
token=pack(dict(slots=slots,phase='readback',turn=4,until=int(time.time())+180))
def post(token,data):
    r=c.post('/practice',content=data,headers={'Origin':'http://127.0.0.1:8771','X-Context':token,'X-Practice':'1','Content-Type':'audio/wav'})
    assert r.status_code==200,r.status_code
    return r.json()
z=io.BytesIO()
with wave.open(z,'wb') as w:
    w.setparams((1,2,16000,0,'NONE','NONE'))
    w.writeframes(bytes(32000))
retry=post(token,z.getvalue())
assert retry['retry'] and unpack(retry['context'])['slots']==slots
assert post(retry['context'],speak('yes correct'))['phase']=='review'
assert post(token,speak('no'))['phase']=='correct'
assert post(token,speak('not correct'))['phase']=='correct'
print('PASS silence preserves F15 x 50, yes correct ends practice, no and not correct request correction')
