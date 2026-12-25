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
bundled_git=Path(sys.executable).parent.parent/'native/git/cmd/git.exe'
def git(*args):
    executable=str(bundled_git) if bundled_git.is_file() else 'git'
    return subprocess.check_output([executable,'-c','safe.directory='+source.as_posix(),'--no-optional-locks',*args],cwd=source)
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
automatic='--retell-auto' in sys.argv
loopback=next((flag for flag in ('--retell-loopback-auto','--retell-loopback') if flag in sys.argv),None)
trial=next((x for x in ('--twilio-local','--twilio-trial') if x in sys.argv),None)
manual=trial or automatic or loopback or '--retell-reviewed' in sys.argv
if manual:
    mode='--retell-auto' if automatic else '--retell-reviewed'
    if loopback: mode=loopback
    if trial: mode=trial
    if not __debug__ or sys.argv[2:]!=['--exercise',mode,'F15','50','each']:
        raise SystemExit('Dedicated reviewed synthetic RFQ only')
    reviewed=uuid.UUID(Path('runtime/'+mode[2:]+'.ticket').read_text().strip())
    assert reviewed.version==5
    sys.argv[3:]=['--monitor-fixture']
mobile=next((x for x in sys.argv if x.startswith('--mobile-')),None)
if mobile:
    import re
    from src.mobile_ticket import resolve
    match=re.fullmatch(r'--mobile-([a-f0-9]{10})',mobile)
    if not __debug__ or not match or sys.argv[2:4]!=['--exercise',mobile]:
        raise SystemExit('Dedicated sandbox run only')
    with lab.connect() as db:
        db.execute('set transaction read only')
        mobile_sid,mobile_line,mobile_origin=resolve(db,match[1])
        receipt=db.execute('select receipt from p02_v1 where ticket=%s',(mobile_sid,)).fetchone()
    expected=[mobile_line['sku'],str(mobile_line['quantity']),'each']
    if sys.argv[4:]!=expected and not (receipt and receipt[0] and not sys.argv[4:]):
        raise SystemExit('Review requires exact SKU, quantity and unit')
    del sys.argv[4:]
vapi=mobile or next((x for x in ('--vapi-fixture','--vapi-live') if x in sys.argv),None)
if '--monitor-fixture' in sys.argv or vapi:
    os.environ['PYTHONPATH']=os.pathsep.join(str(lab.ROOT/'runtime'/p) for p in
                                              ('p02-deps','retell-desktop-deps'))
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
    monitor=bool(vapi) or '--monitor-fixture' in sys.argv
    rfq=monitor or '--rfq-fixture' in sys.argv
    if rfq:
        if set(sys.argv[2:]) - ({'--recover-rejected-409'} if monitor else set()) != {'--exercise',(vapi or '--monitor-fixture') if monitor else '--rfq-fixture'}:
            raise ValueError('incompatible test modes')
        from check import api as request,evt
        from src.retell_review import review_event
        sid=uuid.uuid5(uuid.NAMESPACE_URL,'urn:bvg:synthetic:reviewed-rfq:v1')
        line=dict(sku='F15',quantity=50,unit='each')
        if monitor:
            if trial:
                provider='Twilio'
            else:
                from retell_monitor import AGENT
                sid=uuid.uuid5(uuid.NAMESPACE_URL,f'urn:bvg:retell:v1:{AGENT}:fixture_monitor_v1')
                provider='Retell'
            if manual:
                sid=reviewed
                with lab.connect() as db:
                    prior=db.execute('select receipt from p02_v1 where ticket=%s',(sid,)).fetchone()
                if prior:
                    assert prior[0]
                else:
                    assert len([r for r in request('queue',role='desk') if r['ticket']==str(sid) and r['status']=='callback' and r['rev']==1])==1
                with core.db() as db:
                    before=db.execute('select count(*) as n from cases').fetchone()['n']
            if mobile:
                provider='Vapi'
                sid,line=mobile_sid,mobile_line
                with lab.connect() as db:
                    trail=db.execute('select action,created from events_v1 where ticket=%s order by rev',(sid,)).fetchall()
                    prior=db.execute('select receipt from p02_v1 where ticket=%s',(sid,)).fetchone()
                    if prior:
                        assert prior[0] and [r[0] for r in trail]==['human','edit','confirm','verify','approve']
                    else:
                        assert len(trail)==1
                        assert len([r for r in request('queue',role='desk') if r['ticket']==str(sid) and r['status']=='callback'])==1
                with core.db() as db:
                    before=db.execute('select count(*) as n from cases').fetchone()['n']
            elif vapi:
                provider='Vapi'
                cid='fixture' if vapi=='--vapi-fixture' else str(uuid.UUID(Path('runtime/vapi-live.id').read_text()))
                sid=uuid.uuid5(uuid.NAMESPACE_URL,'urn:bvg:vapi:v1:'+cid)
            original=request('history/'+str(sid),role='desk')[0]
            assert original['action']=='human' and original['source']==f"Unconfirmed {provider} readback: {line['sku']} x {line['quantity']} each"
            with lab.connect() as db:
                held=db.execute('select result from events_v1 where ticket=%s and rev=1',(sid,)).fetchone()[0]
            assert held['ticket']==str(sid) and held['source']==original['source']
        else:
            held=request('turn',review_event(sid,dict(name='request_rfq_review',args=line),
                        lambda s:request('search_product?sku='+s)))
        def step(old,text,action,role):
            event=evt(text,action,old)
            event['event']=str(uuid.uuid5(sid,action))
            return request('turn',event,role)
        assert held['status']=='callback'
        edited=step(held,f"quote {line['sku']} {line['quantity']} each",'edit','desk')
        if mobile:
            assert all(edited['fields'][k]==line[k] for k in ('sku','quantity','unit'))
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
    if mobile: assert all(f[k]==line[k] for k in ('sku','quantity','unit'))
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
        if monitor and '--recover-rejected-409' in sys.argv:
            fp=sha256(raw).hexdigest()
            assert core.parse(raw,'txt')['sha']==fp
            with lab.connect() as db:
                assert db.execute('select digest,receipt from p02_v1 where ticket=%s',(sid,)).fetchone()==(fp,None)
            with core.db() as db:
                assert not db.execute('select case_id from sources where sha=%s',(fp,)).fetchone()
            upload()
            with core.db() as db:
                cid=db.execute('select case_id from sources where sha=%s',(fp,)).fetchone()['case_id']
            observed=client.get('/cases/'+cid,headers=headers).json()['case']
            assert observed['status']=='hold' and not observed['order'] and not observed['quote']
            reconcile(a['ticket'],fp,cid)
        def direct(body):
            assert body==raw and not prior
            return upload()
        if manual:
            assert all(f[k]==line[k] for k in line)
        try:cid=submit(a,direct if mobile or manual else drop_reply)
        except TimeoutError:
            if mobile or manual: raise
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
    if monitor:
        record['origin']='Synthetic monitor events, same Gateway ticket, scripted lab roles, no hosted call'
        assert record['status']=='hold' and record['events'].count('intake')==1
        if vapi:
            record['origin']=vapi[2:]+' synthetic speech scenario, scripted lab roles'
        if mobile:
            assert counts['cases']==before+int(not prior)
            assert record['classification']=='rfq' and record['events']==['intake']
            assert all(f[k]==line[k] for k in ('sku','quantity','unit'))
            assert not prior or prior[0]==case['id']
            record.update(origin='Vapi mobile voice, owner-confirmed practice data, scripted sandbox roles',
                          mode='LOCAL_LIVE isolated P02 ASGI E03',before=before,order=False,quote=False,
                          cached_before=bool(prior))
            if mobile_origin=='synthetic':record['origin']='Synthetic mobile fixture, no hosted call, scripted sandbox roles'
            if prior: vapi+='-replay'
        if manual:
            assert counts['cases']==before+int(not prior)
            assert record['classification']=='rfq'
            assert not prior or prior[0]==case['id']
            record.update(origin='Manual projection of synthetic Retell readback after intent rejection, scripted sandbox roles',cached_before=bool(prior))
            if automatic:
                record['origin']='Retell Monitor synthetic voice, automated sandbox roles only'
            vapi=mode+('-replay' if prior else '')
            if loopback: record['origin']='Local WebSocket replay of synthetic phrases, no hosted call'
            if trial: record['origin']=trial[2:]+' fixed synthetic RFQ, scripted lab roles only'
        (lab.ROOT/'evidence'/((vapi[2:] if vapi else 'monitor')+'-p02.json')).write_text(json.dumps(record,indent=2))
        print(record['status'],record['counts'],record['events'])
        assert not git('status','--porcelain')
        sys.exit(0)
    print(record)
    (lab.ROOT/('evidence/rfq-fixture-p02.json' if rfq else 'evidence/guided-p02.json' if '--guided' in sys.argv else 'evidence/browser_p02.json' if '--browser' in sys.argv else 'evidence/p02.json')).write_text(json.dumps(record,indent=2))
assert not git('status','--porcelain')



