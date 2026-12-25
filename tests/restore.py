import lab,os,uuid,subprocess
from lab import connect,ROOT,key,port,psycopg
name='restore_'+uuid.uuid4().hex[:12]
base=ROOT/'.deps'/'pgserver'/'pginstall'/'bin'
native=ROOT/'runtime'/'pg16'/'pgserver'/'pginstall'/'bin'
if (native/'pg_dump.exe').is_file():base=native
file=ROOT/'runtime'/(name+'.dump')
def invoke(tool,db,*args):
    subprocess.run([base/(tool+'.exe'),'-h','127.0.0.1','-p',str(port),'-U','voice_lab','-d',db,*args],
        env={**os.environ,'PGPASSWORD':key.read_text().strip()},check=True)
def snapshot(db):
    # Compare stable data only. The overdue flag changes with wall time.
    queries={
        'events':'select * from events_v1 order by id',
        'assignments':'select * from desk_tasks_v1 order by ticket,version',
        'open':'select ticket,version,team,task,due from desk_open_v1 order by ticket',
        'receipts':'select * from p02_v1 order by ticket',
    }
    return {label:db.execute(sql).fetchall() for label,sql in queries.items()}
with connect() as db:
    db.autocommit=True
    db.execute('create database '+name)
    try:
        with db.transaction():
            db.execute('set transaction isolation level repeatable read read only')
            point=db.execute('select pg_export_snapshot()').fetchone()[0]
            expected=snapshot(db)
            invoke('pg_dump','postgres','-Fc','--snapshot='+point,'-f',file)
        invoke('pg_restore',name,'--exit-on-error',file)
        with psycopg.connect(host='127.0.0.1',port=port,user='voice_lab',password=key.read_text().strip(),dbname=name) as test:
            actual=snapshot(test)
            for label,rows in expected.items():
                if actual[label]!=rows:raise RuntimeError('Restore mismatch: '+label)
            print('PASS disposable restore',{label:len(rows) for label,rows in actual.items()})
    finally:
        db.execute('drop database '+name)
        file.unlink(missing_ok=True)
