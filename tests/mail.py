from voicemail import *
from pathlib import Path
raw=Path('runtime/clip0.wav').read_bytes()
e=uuid.uuid4()
enqueue(e,raw)
enqueue(e,raw)
try:enqueue(e,b'changed')
except ValueError:pass
else:raise AssertionError
j=claim()
assert j[0]==e
with lab.connect() as db:db.execute("update mailbox_v1 set until_at=now()-interval '1 second' where id=%s",(e,))
k=claim()
try:process(j)
except ValueError:pass
else:raise AssertionError
s=process(k)
assert s['fields']['quantity']==15
enqueue(uuid.uuid4(),b'corrupt')
assert process(claim())['status']=='callback'
print('PASS duplicate, changed bytes conflict, expired lease, fenced stale worker, recovery, corrupt callback')
