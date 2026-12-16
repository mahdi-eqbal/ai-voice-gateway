import lab,os,uuid,subprocess
from lab import connect,ROOT,key,port,psycopg
name='restore_'+uuid.uuid4().hex[:12]
base=ROOT/'.deps'/'pgserver'/'pginstall'/'bin'
file=ROOT/'runtime'/(name+'.dump')
def invoke(tool,db,*args):
    subprocess.run([base/(tool+'.exe'),'-h','127.0.0.1','-p',str(port),'-U','voice_lab','-d',db,*args],
        env={**os.environ,'PGPASSWORD':key.read_text().strip()},check=True)
query="select count(*),md5(string_agg(result::text,',' order by id)) from events_v1"
with connect() as db:
    db.autocommit=True
    expected=db.execute(query).fetchone()
    db.execute('create database '+name)
    try:
        invoke('pg_dump','postgres','-Fc','-f',file)
        invoke('pg_restore',name,'--exit-on-error',file)
        with psycopg.connect(host='127.0.0.1',port=port,user='voice_lab',password=key.read_text().strip(),dbname=name) as test:
            assert test.execute(query).fetchone()==expected
            print('PASS restore into disposable DB, event count and ordered JSON digest',expected)
    finally:
        db.execute('drop database '+name)
        file.unlink(missing_ok=True)
