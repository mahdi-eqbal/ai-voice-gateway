from src.review_fixture import ReviewFixture
from uuid import uuid4
import json,concurrent.futures as cf
from pathlib import Path
_,a=json.loads(Path('runtime/restart.json').read_text())
f=ReviewFixture()
e=str(uuid4())
def send(event=e,artifact=a,account='LAB-01',**kw):return f.submit(event,artifact,account=account,**kw)
def denied(exc,**kw):
    try:send(**kw)
    except exc:return
    raise AssertionError
denied(PermissionError,account=None)
denied(PermissionError,artifact=dict(a,status='confirmed'))
denied(TimeoutError,lose_reply=True)
denied(RuntimeError)
r=f.reconcile(e,'LAB-01')
assert send()==r
denied(ValueError,artifact=dict(a,binding='changed'))
assert send(str(uuid4()))!=r
with cf.ThreadPoolExecutor(5) as pool:
    assert all(x==r for x in pool.map(send,[e]*20))
print('FIXTURE PASS review-only, identity, replay, conflict, independent event, concurrent, lost reply, reconcile')
