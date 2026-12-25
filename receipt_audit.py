"""Read-only cross-check of Gateway and sandbox receipts. Never retries a handoff."""
import sys,json,hashlib
from pathlib import Path
import psycopg,lab
from src.mobile_ticket import resolve
from src.handoff import encode

def check(ref):
    with lab.connect() as g:
        g.execute('set transaction isolation level repeatable read read only')
        sid,line,origin=resolve(g,ref)
        report=dict(reference=ref,origin=origin,line=line)
        events=g.execute('select action,result from events_v1 where ticket=%s order by rev',(sid,)).fetchall()
        receipt=g.execute('select digest,receipt from p02_v1 where ticket=%s',(sid,)).fetchone()
        if not receipt:
            return dict(report,state='pending_review' if len(events)==1 else 'inspect_gateway')
        if [x[0] for x in events]!=['human','edit','confirm','verify','approve']:
            raise ValueError('unexpected history')
        approved=events[-1][1]
        if approved['ticket']!=str(sid) or any(approved['fields'][k]!=v for k,v in line.items()):
            raise ValueError('changed line')
        digest,cid=receipt
        if hashlib.sha256(encode(approved)).hexdigest()!=digest:
            raise ValueError('digest mismatch')
    key=Path('runtime/p02/state/FenmereLab/p02sim/ledger')
    with psycopg.connect(host='127.0.0.1',port=lab.port,dbname='voice_p02_sandbox',user='voice_e03',
            password=key.read_text(),connect_timeout=3,options='-c default_transaction_read_only=on') as p:
        p.execute('set transaction isolation level repeatable read read only')
        rows=p.execute('select c.id,c.status from sources s join cases c on c.id=s.case_id where s.sha=%s',(digest,)).fetchall()
        if not cid:
            return dict(report,state='unknown_receipt_no_retry',matches=len(rows))
        if rows!=[(cid,'hold')]: raise ValueError('case mismatch')
        history=p.execute('select event from timeline where case_id=%s',(cid,)).fetchall()
        if history!=[('intake',)]: raise ValueError('inspect timeline')
        if p.execute('select exists(select 1 from orders) or exists(select 1 from outbox)').fetchone()[0]:
            raise ValueError('sandbox side effects')
    return dict(report,state='verified_hold',intakes=1,case=cid)

def audit_all():
    """Compare every attempted transfer with isolated intake records in two read-only snapshots."""
    key=Path('runtime/p02/state/FenmereLab/p02sim/ledger')
    with lab.connect() as g, psycopg.connect(host='127.0.0.1',port=lab.port,
            dbname='voice_p02_sandbox',user='voice_e03',password=key.read_text(),
            connect_timeout=3,options='-c default_transaction_read_only=on -c statement_timeout=4000') as p:
        for db in (g,p):
            db.execute('set transaction isolation level repeatable read read only')
        attempts=g.execute("""select h.ticket,h.digest,h.receipt,e.result from p02_v1 h
            left join lateral (select result from events_v1 where ticket=h.ticket
            order by rev desc limit 1) e on true order by h.created""").fetchall()
        orders,outbox=p.execute('select (select count(*) from orders),(select count(*) from outbox)').fetchone()
        rows=p.execute("""select s.sha,c.id,c.status,
            (select array_agg(event) from timeline where case_id=c.id)
            from sources s join cases c on c.id=s.case_id where s.sha=any(%s)""",
            ([a[1] for a in attempts],)).fetchall()
        return summarize(attempts,rows,orders,outbox)

def summarize(attempts,rows,orders,outbox):
    from collections import Counter,defaultdict
    by_hash=defaultdict(list)
    for digest,cid,status,events in rows:
        by_hash[digest].append((cid,status,events))
    ids=Counter(a[2] for a in attempts)
    issues=[]
    for ticket,digest,cid,approved in attempts:
        try:
            valid=approved['ticket']==str(ticket) and hashlib.sha256(encode(approved)).hexdigest()==digest
        except (ValueError,TypeError,KeyError):
            valid=False
        if not valid: reason='approval_mismatch'
        elif not cid: reason='unknown_receipt_no_retry'
        elif ids[cid]!=1: reason='duplicate_receipt'
        elif by_hash[digest]!=[(cid,'hold',['intake'])]: reason='inspect_case_or_history'
        else: continue
        issues.append(dict(ticket=str(ticket),reason=reason))
    return dict(attempts=len(attempts),verified_hold=len(attempts)-len(issues),
                orders=orders,outbox=outbox,issues=issues,
                passed=bool(attempts) and not (issues or orders or outbox))

if __name__=='__main__':
    if sys.argv[1:]==['--all']:
        report=audit_all()
        print(json.dumps(report,indent=2))
        sys.exit(0 if report['passed'] else 2)
    if len(sys.argv)<2: raise SystemExit('Provide tracking code')
    results=[check(ref) for ref in sys.argv[1:]]
    print(json.dumps(results,indent=2))
    if any(r['state']!='verified_hold' for r in results): sys.exit(2)
