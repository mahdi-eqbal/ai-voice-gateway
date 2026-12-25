from uuid import uuid4
import gateway as g
for role in ('caller','verifier'):
    try:g.desk_deadlines(role)
    except g.HTTPException as e:assert e.status_code==403
    else:raise AssertionError(role)
with g.lab.connect() as db,db.transaction(force_rollback=True):
    baseline=g.deadlines(db)
    for seconds,status in [(0,'callback'),(-1,'verified'),(900,'callback'),(901,'callback'),(-1,'cancelled'),(1,'approved_fixture')]:
        ticket=uuid4()
        db.execute("""insert into events_v1(actor,event,fingerprint,ticket,rev,action,result)
            values('desk',%s,'test',%s,1,'edit',%s)""",(uuid4(),ticket,g.Jsonb(dict(status=status))))
        db.execute("""insert into desk_tasks_v1(ticket,version,rev,team,task,due)
            values(%s,1,1,'Technical','Check product',now()+make_interval(secs=>%s))""",(ticket,seconds))
    after=g.deadlines(db)
    assert after['late']==baseline['late']+2 and after['soon']==baseline['soon']+1
print('PASS deadline boundaries, closed states, role checks')
