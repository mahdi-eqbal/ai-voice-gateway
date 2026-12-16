"""Opt-in. Export only committed source modules. Run P02 ASGI in process, isolated DSN."""
import lab, os, sys, subprocess, secrets, json, uuid, datetime
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from psycopg.rows import dict_row
import psycopg
from psycopg import sql
ref='80a288a5e15f953ccd671db3d34a168335610a5e'
source=Path(sys.argv[1]).resolve()
dest=lab.ROOT/'runtime/p02'
def git(*args):
    return subprocess.check_output(['git','-c','safe.directory='+source.as_posix(),'--no-optional-locks',*args],cwd=source)
assert git('rev-parse','HEAD').decode().strip()==ref
assert not git('status','--porcelain')
files=['schema.sql']+[m+'.py' for m in '__init__ api core operators intake erp rules parse_worker execution communications model handoff sourcing followup corrections lines'.split()]
(dest/'product').mkdir(parents=True,exist_ok=True)
for f in files:
    data=git('show',ref+':product/'+f)
    target=dest/'product'/f
    if not target.exists():target.write_bytes(data)
    assert target.read_bytes()==data
os.environ['LOCALAPPDATA']=str(dest/'state')
os.environ['PYTHONPATH']=str(lab.ROOT/'.deps')
os.environ.pop('P02_SHOWCASE',None)
sys.path.insert(0,str(dest))
from product import api,core,operators
assert Path(core.__file__).resolve().parent==dest/'product'
assert core.PRIVATE.is_relative_to(dest)
core.PRIVATE.mkdir(parents=True,exist_ok=True)
assert not (core.PRIVATE/'product.json').exists()
print('Verified source, separate private root and no ERP configuration')
if '--exercise' not in sys.argv:sys.exit(0)
name='voice_p02_sandbox'
pwfile=core.PRIVATE/'ledger'
if not pwfile.exists():
    pwfile.write_text(secrets.token_urlsafe(32))
    with lab.connect() as db:
        db.autocommit=True
        db.execute(sql.SQL("create role voice_e03 login password {}").format(sql.Literal(pwfile.read_text())))
        db.execute('create database voice_p02_sandbox owner voice_e03')
def isolated(name_arg):
    assert name_arg=='p02'
    return psycopg.connect(host='127.0.0.1',port=lab.port,dbname=name,user='voice_e03',
        password=pwfile.read_text(),row_factory=dict_row,connect_timeout=3)
with patch.object(core,'_connect',isolated),TestClient(api.app,raise_server_exceptions=False) as client:
    with core.db() as db:
        assert db.execute('select current_database() as n').fetchone()['n']==name
    core.migrate()
    operators.provision('voice-test','E03')
    session=client.post('/session',headers={'Authorization':'Bearer '+(core.PRIVATE/'operator-voice-test').read_text()})
    assert session.status_code==200,session.status_code
    headers={'Authorization':'Bearer '+session.json()['session']}
    assert client.post('/upload/txt',content=b'test').status_code in (401,403)
    rfq='--rfq-fixture' in sys.argv
    if rfq:
        if set(sys.argv[2:])!={'--exercise','--rfq-fixture'}:
            raise ValueError('incompatible test modes')
        from check import api as request,evt
        from src.retell_review import review_event
        sid=uuid.uuid5(uuid.NAMESPACE_URL,'urn:bvg:synthetic:reviewed-rfq:v1')
        line=dict(sku='F15',quantity=50,unit='each')
        held=request('turn',review_event(sid,dict(name='request_rfq_review',args=line),
                    lambda s:request('search_product?sku='+s)))
        def step(old,text,action,role):
            event=evt(text,action,old)
            event['event']=str(uuid.uuid5(sid,action))
            return request('turn',event,role)
        assert held['status']=='callback'
        edited=step(held,'quote F15 50 each','edit','desk')
        confirmed=step(edited,'yes','confirm','caller')
        verified=step(confirmed,'fixture contact checked','verify','verifier')
        a=step(verified,'review only','approve','desk')
        events=[(e['action'],) for e in request('history/'+str(sid),role='desk')]
        assert events==[(x,) for x in ('human','edit','confirm','verify','approve')]
    elif '--browser' in sys.argv:
        from check import api as request,evt
        ticket=json.loads(Path('evidence/handsfree.json').read_text())['states'][-1]['ticket'] if '--guided' in sys.argv else Path('runtime/browser-ticket.txt').read_text()
        state=request('status/'+ticket)
        if state['status']=='confirmed':
            state=request('turn',evt('fixture contact checked','verify',state),'verifier')
        if state['status']=='verified':
            state=request('turn',evt('review only','approve',state),'desk')
        assert state['status']=='approved_fixture'
        with lab.connect() as db:
            events=db.execute('select action,result from events_v1 where ticket=%s order by rev',(ticket,)).fetchall()
        assert any(e[1].get('media') for e in events) and any(e[0]=='edit' for e in events)
        a=state
    else:
        a=json.loads((lab.ROOT/'runtime/restart.json').read_text())[1]
    assert a['status']=='approved_fixture'
    with lab.connect() as db:
        assert db.execute("select result from events_v1 where ticket=%s and action='approve'",(a['ticket'],)).fetchone()[0]==a
    f=a['fields']
    assert f['unit']=='each' and f['sku'] in ('F15','F50','V20') and 1<=f['quantity']<=99
    raw=f"RFQ\nPlease quote {f['quantity']} each of {f['sku']}\nVoice event {a['ticket']}\n".encode()
    def upload():
        res=client.post('/upload/txt',headers=headers,content=raw)
        assert res.status_code==200,res.status_code
        return res.json()
    if rfq or '--browser' in sys.argv:
        from src.handoff import encode,submit,reconcile
        from hashlib import sha256
        assert encode(a)==raw
        def drop_reply(body):
            assert body==raw
            upload()
            raise TimeoutError
        try:cid=submit(a,drop_reply)
        except TimeoutError:
            try:submit(a,lambda b:sys.exit('unsafe replay'))
            except RuntimeError:pass
            else:raise AssertionError
            fp=sha256(raw).hexdigest()
            with core.db() as db:
                hit=db.execute('select case_id from sources where sha=%s',(fp,)).fetchone()
            cid=hit['case_id']
            observed=client.get('/cases/'+cid,headers=headers).json()['case']
            assert observed['status']=='hold' and not observed['order'] and not observed['quote']
            reconcile(a['ticket'],fp,cid)
        assert submit(a,lambda b:sys.exit('unsafe replay'))==cid
        case=client.get('/cases/'+cid,headers=headers).json()['case']
    else:
        case=upload()
    assert case['status']=='hold' and not case['order'] and not case['quote']
    if not rfq and '--browser' not in sys.argv:assert upload()['id']==case['id']
    if '--race' in sys.argv:
        from concurrent.futures import ThreadPoolExecutor
        from src.handoff import submit
        from check import api as request,evt
        def approved():
            state=request('turn',evt(f"quote {f['sku']} {f['quantity']} each"))
            state=request('turn',evt('yes','confirm',state))
            state=request('turn',evt('fixture contact checked','verify',state),'verifier')
            return request('turn',evt('review only','approve',state),'desk')
        def dispatch(body):
            res=client.post('/upload/txt',headers=headers,content=body)
            assert res.status_code==200,res.status_code
            return res.json()
        def pair(body):
            with ThreadPoolExecutor(2) as pool:
                x,y=pool.map(dispatch,[body,body])
            assert x['id']==y['id'] and x['status']==y['status']=='hold'
            return x
        first=approved()
        other=approved()
        one=submit(first,pair)
        two=submit(other,dispatch)
        assert one!=two
        try:submit(dict(first,fields=dict(first['fields'],quantity=99)),dispatch)
        except ValueError:pass
        else:raise AssertionError
        with core.db() as db:
            for k in (one,two):
                assert db.execute("select count(*) as n from timeline where case_id=%s and event='intake'",(k,)).fetchone()['n']==1
            assert db.execute('select count(*) as n from orders').fetchone()['n']==0
            assert db.execute('select count(*) as n from outbox').fetchone()['n']==0
        print('PASS concurrent upload, independent IDs, changed payload denied, one intake each')
        (lab.ROOT/'evidence/p02-race.json').write_text(json.dumps(dict(cases=[one,two],events=[first['ticket'],other['ticket']],same_fields=f,concurrent_same_receipt=True,changed_payload='gateway denied',intake_each=1,orders=0,outbox=0),indent=2))
    detail=client.get('/cases/'+case['id'],headers=headers)
    assert detail.status_code==200,detail.status_code
    d=detail.json()
    lines=d['effective']['lines']
    assert len(lines)==1 and (lines[0]['part'],lines[0]['qty'],lines[0]['unit'])==(f['sku'],f['quantity'],f['unit'])
    with core.db() as db:
        counts={t:db.execute('select count(*) as n from '+t).fetchone()['n'] for t in ('cases','sources','orders','outbox')}
    assert counts['orders']==counts['outbox']==0
    record=dict(commit=ref,mode='LOCAL_LIVE ASGI TestClient, synthetic, DB routing override',at=datetime.datetime.now(datetime.UTC).isoformat(),
        ticket=a['ticket'],case=case['id'],status=case['status'],events=[e['event'] for e in d['events']],
        classification=d['effective'].get('classification'),counts=counts,errors=case['offer']['errors'],replay='same case')
    if rfq:
        record['origin']='independent synthetic operator and caller, no remote confirmation'
    if rfq or '--browser' in sys.argv:
        record.update(parsed_line={key:lines[0][key] for key in ('part','qty','unit')},events_gateway=[e[0] for e in events],replay='receipt cached',fields=f)
    print(record)
    (lab.ROOT/('evidence/rfq-fixture-p02.json' if rfq else 'evidence/guided-p02.json' if '--guided' in sys.argv else 'evidence/browser_p02.json' if '--browser' in sys.argv else 'evidence/p02.json')).write_text(json.dumps(record,indent=2))
assert not git('status','--porcelain')



