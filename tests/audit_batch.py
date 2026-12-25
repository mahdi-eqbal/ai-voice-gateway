import hashlib
from uuid import uuid4
from receipt_audit import summarize,encode

ticket=str(uuid4())
a=dict(ticket=ticket,status='approved_fixture',fields=dict(
    intent='RFQ',date=None,catalog=1,sku='V20',unit='each',quantity=2))
fp=hashlib.sha256(encode(a)).hexdigest()
row=(ticket,fp,'A',a)
case=(fp,'A','hold',['intake'])
assert summarize([row],[case],0,0)['passed']
for rows in ([],[case,case],[(fp,'A','hold',['intake','intake'])],[(fp,'B','hold',['intake'])]):
    assert not summarize([row],rows,0,0)['passed']
for attempts in ([],[row,row],[(ticket,fp,None,a)],[(ticket,'changed','A',a)]):
    assert not summarize(attempts,[case],0,0)['passed']
for side in ((1,0),(0,1)):
    assert not summarize([row],[case],*side)['passed']
print('PASS receipt integrity and negative cases')
