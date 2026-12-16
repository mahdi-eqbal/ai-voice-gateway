"""Review-only adapter. Transport is provided only by the isolated test runner."""
from hashlib import sha256
from uuid import UUID
import lab
def encode(a):
    f=a['fields']
    if (a['status']!='approved_fixture' or f.get('intent')!='RFQ' or f['date'] is not None
        or f['catalog']!=1 or f['sku'] not in ('F15','F50','V20') or f['unit']!='each'
        or type(f['quantity']) is not int or not 1<=f['quantity']<=99):
        raise ValueError('unsupported RFQ')
    return f"RFQ\nPlease quote {f['quantity']} each of {f['sku']}\nVoice event {UUID(a['ticket'])}\n".encode()
def submit(artifact,send):
    raw=encode(artifact)
    fp=sha256(raw).hexdigest()
    ticket=artifact['ticket']
    with lab.connect() as db:
        row=db.execute("select result from events_v1 where ticket=%s and action='approve'",(ticket,)).fetchone()
        if not row or row[0]!=artifact:raise ValueError('unbound artifact')
        db.execute("""create table if not exists p02_v1(ticket uuid primary key, digest text not null,
            receipt text, created timestamptz default now())""")
        new=db.execute("insert into p02_v1(ticket,digest) values(%s,%s) on conflict do nothing returning ticket",(ticket,fp)).fetchone()
        if not new:
            prior=db.execute("select digest,receipt from p02_v1 where ticket=%s",(ticket,)).fetchone()
            if prior[0]!=fp:raise ValueError('conflict')
            if not prior[1]:raise RuntimeError('unknown outcome: reconcile only')
            return prior[1]
    result=send(raw)
    if result['status']!='hold' or result['order'] or result['quote']:raise RuntimeError('unexpected disposition')
    return reconcile(ticket,fp,result['id'])
def reconcile(ticket,fp,case):
    with lab.connect() as db:
        if not db.execute("update p02_v1 set receipt=%s where ticket=%s and digest=%s and receipt is null returning ticket",
                          (case,ticket,fp)).fetchone():raise ValueError('receipt mismatch')
    return case
