"""Same-host cold start. Run with Python 3.12 -I -S -B from outputs."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import uuid

ROOT=Path(__file__).resolve().parents[1]
LIB=ROOT/'runtime/core-isolated/patched'
BIN=LIB/'pgserver/pginstall/bin'


def exercise():
    from fastapi.testclient import TestClient
    from gateway import app
    with TestClient(app,base_url='http://127.0.0.1:8765') as client:
        assert client.get('/health').json()=={'db':1,'mode':'FIXTURE'}
        assert client.get('/v1/queue').status_code==403
        def turn(role, text, action, previous):
            data=dict(ticket=previous.get('ticket',str(uuid.uuid4())),event=str(uuid.uuid4()),
                      previous=previous.get('rev',0),action=action,text=text,
                      binding=previous.get('binding',''))
            headers={'X-Lab-Key':Path('runtime',role+'.key').read_text()}
            def post():
                r=client.post('/v1/turn',headers=headers,json=data)
                assert r.status_code==200,r.status_code
                return r.json()
            result=post()
            assert post()==result
            return result
        draft=turn('caller','quote F15 15 each','draft',{})
        edited=turn('desk','quote F15 50 each','edit',draft)
        assert edited['fields']['sku']=='F15' and edited['fields']['quantity']==50
        cancelled=turn('caller','','cancel',edited)
        assert cancelled['status']=='cancelled'
        import lab, voicemail
        from unittest.mock import patch
        from gateway import voicemail_index
        with lab.connect() as db:
            assert voicemail_index(db)=={}
        event=uuid.uuid4()
        voicemail.enqueue(event,b'invalid synthetic media')
        with patch.object(voicemail,'worker',side_effect=voicemail.HTTPException(422)):
            held=voicemail.process(voicemail.claim(event))
        assert held['status']=='callback'
        def check_counts(expected):
            headers={'X-Lab-Key':Path('runtime/desk.key').read_text(),'X-Queue-View':'index'}
            counts=client.get('/v1/dashboard',headers=headers).json()['mailbox']
            assert tuple(counts['desk_'+k] for k in ('review','unassigned','overdue'))==expected
            rows=client.get('/v1/queue',headers=headers).json()
            item=next(s['voicemail'] for s in rows if s['ticket']==held['ticket'])
            assert item['manual'] and tuple(item[k] for k in ('review','unassigned','overdue'))==expected
        with lab.connect() as db:
            db.execute("update mailbox_v1 set due=now()-interval '1 minute' where id=%s",(event,))
        check_counts((1,1,1))
        with lab.connect() as db:
            db.execute("""insert into desk_tasks_v1(ticket,version,rev,team,task,due)
                values (%s,1,1,'Technical','Review request',now()+interval '15 minutes')""",(held['ticket'],))
        check_counts((1,0,0))
        turn('caller','','cancel',held)
        check_counts((0,0,0))
        from src.phone_fixture import finish
        with lab.connect() as db:
            for disposition in ('answered','caller_cancelled'):
                assert finish(db,uuid.uuid4(),disposition)['ticket'] is None
            for disposition in ('busy','transfer_failed','no_answer'):
                call=uuid.uuid4()
                receipt=finish(db,call,disposition)
                assert receipt==finish(db,call,disposition)
                assert db.execute("select result->>'status' from events_v1 where ticket=%s",
                                  (receipt['ticket'],)).fetchall()==[('callback',)]
            voice_call=uuid.uuid4()
            msg=finish(db,voice_call,'no_answer',b'invalid synthetic recording')
            assert msg==finish(db,voice_call,'no_answer',b'invalid synthetic recording')
            for outcome,audio in [('answered',b''),('no_answer',b'changed')]:
                try: finish(db,voice_call,outcome,audio)
                except ValueError: pass
                else: raise AssertionError('conflicting event')
        with patch.object(voicemail,'worker',side_effect=voicemail.HTTPException(422)):
            result=voicemail.process(voicemail.claim(msg['event']))
        assert result['status']=='callback' and result['ticket']==str(msg['ticket'])
        assert voicemail.claim(msg['event']) is None
        with lab.connect() as db:
            assert db.execute("select count(*) from phone_fixture_v1").fetchone()==(6,)
            assert db.execute("select count(*) from events_v1 where action='approve'").fetchone()==(0,)
        rows=client.get('/v1/queue',headers={'X-Lab-Key':Path('runtime/desk.key').read_text(),'X-Queue-View':'index'}).json()
        assert sorted((r['phone']['outcome'],r['phone']['route']) for r in rows if 'phone' in r)==[
            ('busy','callback'),('no_answer','callback'),('no_answer','voicemail'),('transfer_failed','callback')]
        print('PASS phone dispositions, voicemail, replay, conflicts and desk labels')


def main(scenario=None):
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site):
        sys.exit('Use python -I -S -B tests/clean_fixture.py')
    sys.path.insert(0,str(LIB))
    with tempfile.TemporaryDirectory(prefix='fenmere-cold-') as tmp:
        base=Path(tmp).resolve()
        for name in ['lab.py','gateway.py','commercial.py','voicemail.py','src/schema.sql','src/voice.py',
                     'src/dialogue.py','src/phone_fixture.py','fixtures/catalog.json']:
            dest=base/name
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes((ROOT/name).read_bytes())
        (base/'runtime').mkdir()
        sys.path.insert(0,tmp)
        try:
            import lab
            assert lab.ROOT==base
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0))
                lab.port=sock.getsockname()[1]
            assert lab.port!=55487
            lab.key.write_text(secrets.token_urlsafe(32))
            def pg(cmd,*args):
                subprocess.run([BIN/(cmd+'.exe'),'-D',lab.data,*args],
                               stdout=subprocess.DEVNULL,check=True,timeout=45)
            pg('initdb','-U','voice_lab','-A','scram-sha-256','--pwfile',lab.key,'--locale=C','-E','UTF8')
            try:
                pg('pg_ctl','-w','-l',base/'start.log','-o',
                   f'-h 127.0.0.1 -p {lab.port} -B 2048 -N 24','start')
                (scenario or exercise)()
            finally:
                if (lab.data/'postmaster.pid').exists():
                    pg('pg_ctl','-w','-m','fast','stop')
        finally:
            os.chdir(ROOT)
    if scenario is None:
        print('PASS fresh PostgreSQL, fixture Gateway, roles, draft, correction, replay, cancellation and shutdown')


if __name__=='__main__':
    main()
