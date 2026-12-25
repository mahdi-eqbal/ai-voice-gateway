"""Local synthetic mailbox with lease fencing and idempotent delivery."""
import lab, sys, json, uuid, datetime
from gateway import apply_turn,Turn,worker,digest,Jsonb,HTTPException,os
with lab.connect() as db:
    db.execute("""create table if not exists mailbox_v1(
    id uuid primary key, digest text not null, audio bytea, status text default 'ready',
    lease uuid, until_at timestamptz, created timestamptz default now(), attempts int default 0,
    owner_name text default 'desk', due timestamptz default now()+interval '1 hour')""")
def enqueue(event,raw):
    with lab.connect() as db:
        enqueue_in(db,event,raw)
def enqueue_in(db,event,raw):
    if len(raw)>384044 or os.getenv('INTAKE','on')!='on':raise ValueError('disabled or too large')
    db.execute('insert into mailbox_v1(id,digest,audio) values(%s,%s,%s) on conflict do nothing',(event,digest(raw),raw))
    if db.execute('select digest from mailbox_v1 where id=%s',(event,)).fetchone()[0]!=digest(raw):
        raise ValueError('event conflict')
def claim(only=None):
    with lab.connect() as db:
        return db.execute("""update mailbox_v1 set lease=%s,until_at=now()+interval '30 seconds',
        attempts=attempts+1,status='processing' where id=(select id from mailbox_v1
        where (%s::uuid is null or id=%s) and
        (status='ready' or (status='processing' and (until_at is null or until_at<=now()))) order by created,id
        limit 1 for update skip locked) returning id,lease,audio,attempts""",(uuid.uuid4(),only,only)).fetchone()
def process(job):
    event,token,raw,n=job
    ticket=uuid.uuid5(event,'voicemail.v1')
    try:
        if n>3:raise HTTPException(422)
        result=json.loads(worker('decode',raw))
    except HTTPException:
        result=dict(text='',error='manual triage')
    with lab.connect() as db:
        if not db.execute('select 1 from mailbox_v1 where id=%s and lease=%s and until_at>now() for update',(event,token)).fetchone():
            raise ValueError('lost lease')
        db.execute("insert into media_v1 values(%s,'caller',%s,%s,%s,now()) on conflict do nothing",
                   (ticket,digest(raw),raw if 'error' not in result else None,Jsonb(result)))
        state=apply_turn(Turn(event=ticket,ticket=ticket,previous=0,action='draft',media=ticket),'caller',db)
        db.execute("update mailbox_v1 set status=%s,audio=null,lease=null,until_at=null where id=%s",
                   ('manual' if 'error' in result else 'delivered',event))
        return state
def expire():
    with lab.connect() as db:
        return db.execute("update media_v1 set pcm=null where created < now()-interval '1 day' and pcm is not null").rowcount
def watch(seconds):
    """Bounded local worker. Only claim synthetic mailbox entries, never run retention here."""
    import time
    if not 1<=seconds<=3600:raise ValueError('duration must be 1..3600 seconds')
    deadline=time.monotonic()+seconds
    processed=0
    with lab.connect() as control:
        control.autocommit=True
        if not control.execute('select pg_try_advisory_lock(876502)').fetchone()[0]:
            raise RuntimeError('mailbox worker already active')
        while time.monotonic()<deadline:
            if os.getenv('INTAKE','on')!='on':break
            control.execute('select 1')
            job=claim()
            if job:
                status=process(job)['status']
                processed+=1
                print('processed',processed,status,flush=True)
            else:
                time.sleep(max(0,min(5,deadline-time.monotonic())))
    return processed

if __name__=='__main__':
    if sys.argv[1:2]==['--watch']:
        if len(sys.argv)!=3:raise SystemExit('Use --watch SECONDS (1..3600)')
        print('worker complete',watch(int(sys.argv[2])))
        sys.exit(0)
    if len(sys.argv)==3:
        name=lab.ROOT/'runtime'/sys.argv[2]
        if name.resolve().parent!=(lab.ROOT/'runtime') or name.suffix!='.wav':raise ValueError('runtime WAV only')
        enqueue(uuid.UUID(sys.argv[1]),name.read_bytes()[:384045])
    if os.getenv('INTAKE','on')=='on':
        for _ in range(10):
            job=claim()
            if not job:break
            print(process(job)['status'])
    print('expired',expire())

