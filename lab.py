"""Local-only disposable PostgreSQL cluster. Keep credentials inside ignored runtime."""
import os, sys, secrets, subprocess, pathlib, time
ROOT=pathlib.Path(__file__).resolve().parent
os.chdir(ROOT)
if os.path.isfile(ROOT/'.deps'/'psycopg'/'__init__.py'):
    sys.path.insert(0,str(ROOT/'.deps'))
else:
    for folder in ('p02-deps','retell-desktop-deps'):
        sys.path.insert(0,str(ROOT/'runtime'/folder))
patched=ROOT/'runtime/core-isolated/patched'
if patched.is_dir():sys.path.insert(0,str(patched))
import psycopg
data=ROOT/'runtime'/'pg'
key=data.parent/'db.key'
port=55487
def connect():
    return psycopg.connect(host='127.0.0.1',port=port,user='voice_lab',dbname='postgres',
        password=key.read_text().strip(),connect_timeout=3,sslmode='disable',options='-c statement_timeout=4000')
def binary(name,*args):
    base=ROOT/'runtime'/'pg16'
    if not base.is_dir():
        base=ROOT/'.deps'
    subprocess.run([base/'pgserver'/'pginstall'/'bin'/(name+'.exe'),*args],check=True)
if __name__=='__main__':
    data.parent.mkdir(exist_ok=True)
    if sys.argv[1:]==['stop']:
        binary('pg_ctl','-D',data,'-m','fast','stop')
    else:
        if not (data/'PG_VERSION').exists():
            data.mkdir(exist_ok=True)
            if not key.exists(): key.write_text(secrets.token_urlsafe(32))
            binary('initdb','-D',data,'-U','voice_lab','-A','scram-sha-256','--pwfile',key,'--locale=C','-E','UTF8')
        if not (data/'postmaster.pid').exists():
            binary('postgres','-D',data,'-h','127.0.0.1','-p',str(port),'-B','2048','-N','24')
            sys.exit(0)
        with connect() as db:
            print(db.execute('select version(),inet_server_addr()').fetchone())
