from unittest.mock import patch
from uuid import uuid4
import voicemail as mail
from gateway import dashboard

assert not dashboard('desk')['mailbox']['watching']
event=uuid4()
mail.enqueue(event,b'invalid synthetic sample')
with mail.lab.connect() as db:
    db.execute("update mailbox_v1 set status='processing',until_at=null where id=%s",(event,))
assert dashboard('desk')['mailbox']['stalled']>=1
def decode(*args):
    assert dashboard('desk')['mailbox']['watching']
    try:mail.watch(1)
    except RuntimeError as err:assert 'already active' in str(err)
    else:raise AssertionError('duplicate watcher')
    raise mail.HTTPException(422)
claim=mail.claim
with patch.object(mail,'worker',decode),patch.object(mail,'claim',lambda:claim(event)):
    assert mail.watch(2)==1
assert not dashboard('desk')['mailbox']['watching']
with mail.lab.connect() as db:
    assert db.execute('select status,audio,lease,until_at from mailbox_v1 where id=%s',(event,)).fetchone()==('manual',None,None,None)
print('PASS worker fencing, abandoned message recovery, manual review and clean shutdown')
