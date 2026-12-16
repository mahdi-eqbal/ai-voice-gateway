"""Review receipt protocol simulation only. This module has no network transport."""
from hashlib import sha256
import json
from uuid import UUID
class ReviewFixture:
    def __init__(self):
        self.receipts={}
        self.frozen=set()
    def submit(self,external_event,artifact,*,account,lose_reply=False):
        if account!='LAB-01' or artifact.get('status')!='approved_fixture':
            raise PermissionError
        key=(account,UUID(external_event))
        if key in self.frozen:raise RuntimeError('reconcile first')
        body=json.dumps(artifact,sort_keys=True).encode()
        digest=sha256(body).hexdigest()
        row=self.receipts.setdefault(key,dict(case='SIM-'+str(key[1]),digest=digest,state='review_only'))
        if row['digest']!=digest:raise ValueError('conflict')
        if lose_reply:
            self.frozen.add(key)
            raise TimeoutError
        return row.copy()
    def reconcile(self,external_event,account):
        key=(account,UUID(external_event))
        row=self.receipts[key]
        self.frozen.discard(key)
        return row.copy()
