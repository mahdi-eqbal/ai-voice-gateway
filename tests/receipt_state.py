import gateway as g
with g.lab.connect() as db:
    row=db.execute("""select p.ticket,e.result,p.digest,p.receipt from p02_v1 p
        join events_v1 e on e.ticket=p.ticket and e.action='approve' where p.receipt is not null limit 1""").fetchone()
    assert row
    ticket,a,fp,case=row
    assert g.classify_receipt(*row,1)==dict(state='received',case=case)
    for bad in [(ticket,a,fp,None,1),(ticket,a,fp,case,2),(ticket,a,'changed',case,1),
                (ticket,None,fp,case,1),(ticket,dict(a,ticket='other'),fp,case,1)]:
        assert g.classify_receipt(*bad)==dict(state='reconcile')
    print('PASS receipt checks',g.dashboard('desk')['receipts'])
