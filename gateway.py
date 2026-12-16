import lab, os, re, secrets, json, hashlib, subprocess, sys, threading
from pathlib import Path
from uuid import UUID,uuid4
from typing import Literal
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import FileResponse,Response
from pydantic import BaseModel,Field,ConfigDict
from psycopg.types.json import Jsonb
from src.voice import catalog
from src.dialogue import project
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
keys={}
for role in ('caller','desk','verifier'):
    path=Path('runtime')/(role+'.key')
    if not path.exists():path.write_text(secrets.token_urlsafe(32))
    keys[path.read_text().strip()]=role
with lab.connect() as db: db.execute(Path('src/schema.sql').read_text())
def require(ok,code=403):
    if not ok: raise HTTPException(code,'blocked')
def actor(request:Request):
    role=keys.get(request.headers.get('x-lab-key'))
    require(role)
    return role
@app.middleware('http')
async def guard(req,call):
    if (req.headers.get('host')!='127.0.0.1:8765' or
        req.headers.get('origin','http://127.0.0.1:8765')!='http://127.0.0.1:8765' or
        'transfer-encoding' in req.headers or
        (req.method=='POST' and not req.headers.get('content-length','').isdigit())):
        return Response(status_code=403)
    if req.method=='POST' and not keys.get(req.headers.get('x-lab-key')):return Response(status_code=403)
    if int(req.headers.get('content-length','0'))>(384044 if req.url.path=='/v1/audio' else 4096):
        return Response(status_code=413)
    out=await call(req)
    out.headers['Cache-Control']='no-store'
    out.headers['Content-Security-Policy']="default-src 'self'; media-src blob:; frame-ancestors 'none'; base-uri 'none'"
    if req.url.path=='/device':out.headers['Content-Security-Policy'] += "; connect-src 'none'; form-action 'none'"
    return out
@app.get('/')
def home():return FileResponse('src/index.html')
@app.get('/capture.js')
def capture():return FileResponse('src/capture.js',media_type='application/javascript')
@app.get('/device')
def device():return FileResponse('src/device.html',headers={'Permissions-Policy':'microphone=(self)'})
@app.get('/device.js')
def device_script():return FileResponse('src/device.js',media_type='application/javascript')
@app.get('/desk.css')
def css():return FileResponse('src/desk.css',media_type='text/css')
@app.get('/ui.js')
def script():return FileResponse('src/ui.js',media_type='application/javascript')
@app.get('/health')
def health():
    with lab.connect() as db:return {'db':db.execute('select 1').fetchone()[0],'mode':'FIXTURE'}
@app.get('/v1/search_product')
def search(sku:str,user=Depends(actor)):
    require(sku in catalog,404)
    return {'sku':sku,'name':catalog[sku],'unit':'each','catalog':1}
class Turn(BaseModel):
    model_config=ConfigDict(extra='forbid')
    event:UUID
    ticket:UUID
    previous:int=Field(strict=True,ge=0,le=10000)
    action:Literal['draft','edit','confirm','verify','approve','human','ack']
    text:str=Field('',max_length=160,strict=True)
    binding:str=Field('',max_length=64)
    media:UUID|None=None

def digest(data):return hashlib.sha256(data).hexdigest()
def parse(text):
    m=re.fullmatch(r'quote ([A-Z][0-9]{2}) ([1-9][0-9]?) each',text.strip())
    if m and m[1] in catalog:
        return dict(sku=m[1],quantity=int(m[2]),unit='each',date=None,intent='RFQ',catalog=1)
    return None

@app.post('/v1/turn')
def turn(t:Turn,user=Depends(actor)):
    with lab.connect() as db:return apply_turn(t,user,db)

def apply_turn(t,user,db):
    a=t.action
    allowed={'caller':{'draft','confirm','human'},'desk':{'edit','approve','ack'},'verifier':{'verify'}}
    require(a in allowed[user])
    require(os.getenv('INTAKE' if user=='caller' else 'REVIEW','on')=='on',503)
    fp=digest(t.model_dump_json().encode())
    with db.transaction():
        db.execute('select pg_advisory_xact_lock(876501)')
        old=db.execute('select fingerprint,result from events_v1 where actor=%s and event=%s',(user,t.event)).fetchone()
        if old:
            require(old[0]==fp,409)
            return old[1]
        row=db.execute('select result from events_v1 where ticket=%s order by rev desc limit 1',(t.ticket,)).fetchone()
        state=row[0] if row else dict(ticket=str(t.ticket),rev=0,status='new')
        require(t.previous==state['rev'] and state['status'] not in ('approved_fixture','cancelled'),409)
        before=state['status']
        state['rev']+=1
        if a in ('draft','edit','human'):
            require(a!='edit' or row,409)
            text=t.text
            interactive=False
            if t.media:
                require(a=='draft' and not text,422)
                result=db.execute('select result from media_v1 where id=%s and actor=%s',(t.media,user)).fetchone()
                require(result and result[0],404)
                interactive=result[0].get('dialog',False)
                if interactive:
                    require(before not in ('confirmed','verified','acknowledged'),409)
                    text=project(state,result[0]['heard'])
                else:
                    text=result[0]['text']
            if not interactive:
                for key in ('slots','phase','prompt'):state.pop(key,None)
            fields=parse(text) if a!='human' else None
            state.update(fields=fields,source=text,media=str(t.media) if t.media else None,
                         status=('audio_hold' if t.media else 'validated') if fields else 'callback',owner='desk')
            if interactive and state['phase']=='cancelled':
                state.update(status='cancelled',owner=None)
            if interactive and state['phase'] in ('quantity','product','correct','retry'):
                state['status']='clarifying'
            state['binding']=digest(json.dumps([state['ticket'],state['rev'],fields],sort_keys=True).encode())
        elif a=='ack':
            require(before=='callback',409)
            state.update(status='acknowledged')
        else:
            require(not state.get('media'),409)
            require(before=={'confirm':'validated','verify':'confirmed','approve':'verified'}[a],409)
            require(t.binding==state['binding'] and parse(state['source'])==state['fields'],409)
            require(not t.media and t.text=={'confirm':'yes','verify':'fixture contact checked','approve':'review only'}[a],422)
            state['status']={'confirm':'confirmed','verify':'verified','approve':'approved_fixture'}[a]
            if a=='approve':state['receipt']='FIXTURE-'+str(t.ticket)
        db.execute('insert into events_v1(actor,event,fingerprint,ticket,rev,action,result) values(%s,%s,%s,%s,%s,%s,%s)',
            (user,t.event,fp,t.ticket,state['rev'],a,Jsonb(state)))
        return state
@app.get('/v1/status/{ticket}')
def status(ticket:UUID,user=Depends(actor)):
    with lab.connect() as db:
        row=db.execute('select result from events_v1 where ticket=%s order by rev desc limit 1',(ticket,)).fetchone()
        require(row,404)
        return row[0]
@app.get('/v1/history/{ticket}')
def history(ticket:UUID,user=Depends(actor)):
    require(user=='desk')
    with lab.connect() as db:
        events=db.execute('''select e.rev,e.action,e.result->>'phase',e.result->>'media',
            m.result->>'heard',e.result->>'source',e.result->>'prompt'
            from events_v1 e left join media_v1 m on m.id::text=e.result->>'media'
            where e.ticket=%s order by e.rev limit 100''',(ticket,)).fetchall()
        require(events,404)
        return [dict(zip(('rev','action','phase','media','heard','source','prompt'),r)) for r in events]
@app.get('/v1/queue')
def queue(user=Depends(actor)):
    require(user!='caller')
    with lab.connect() as db:
        return [r[0] for r in db.execute('select result from (select distinct on(ticket) result,id,ticket from events_v1 order by ticket,id desc) q order by id desc limit 100')]
slots=threading.BoundedSemaphore(2)
def worker(mode,raw):
    require(slots.acquire(False),429)
    try:
        return subprocess.run([sys.executable,'src/voice.py',mode],input=raw,stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,timeout=8,check=True,env={**os.environ,'PYTHONPATH':str(lab.ROOT/'.deps')}).stdout
    except subprocess.SubprocessError:raise HTTPException(422,'media unavailable')
    finally:slots.release()
@app.post('/v1/audio')
async def audio(req:Request,dialog:bool=False,user=Depends(actor)):
    from fastapi.concurrency import run_in_threadpool
    require(user=='caller' and os.getenv('INTAKE','on')=='on')
    require(req.headers.get('content-type')=='audio/wav',415)
    raw=await req.body()
    result=json.loads(await run_in_threadpool(worker,'dialog' if dialog else 'decode',raw))
    result['dialog']=dialog
    mid=uuid4()
    with lab.connect() as db:
        db.execute('insert into media_v1 values(%s,%s,%s,%s,%s,now())',(mid,user,digest(raw),raw,Jsonb(result)))
    return dict(media=mid,**result)
@app.get('/v1/replay/{mid}')
def replay(mid:UUID,user=Depends(actor)):
    require(user=='desk')
    with lab.connect() as db:
        row=db.execute("select pcm from media_v1 where id=%s and created>now()-interval '1 day'",(mid,)).fetchone()
        require(row and row[0],404)
        return Response(bytes(row[0]),media_type='audio/wav')
@app.get('/v1/reply/{ticket}')
def reply(ticket:UUID,rev:int,user=Depends(actor)):
    require(user=='caller')
    with lab.connect() as db:
        row=db.execute('select result from events_v1 where ticket=%s order by rev desc limit 1',(ticket,)).fetchone()
        require(row and row[0]['rev']==rev,409)
        s=row[0]; f=s['fields']
        message='Please specify product, quantity and unit or ask for a human.'
        if s.get('prompt'):message=s['prompt']
        elif s['status']=='audio_hold':
            message=f"Unverified speech. I heard {catalog[f['sku']]}, quantity {f['quantity']} each. Held for human review."
        elif s['status']=='validated':
            message=f"Request for quotation. {catalog[f['sku']]}, quantity {f['quantity']} each. Date unspecified. Confirm or correct."
        elif s['status']=='confirmed': message='Queued for review. No order has been placed.'
        elif s['status']=='callback':message='Callback requested. Please clarify the product and quantity.'
        return Response(worker('tts',message.encode()),media_type='audio/wav')
if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8765,access_log=False,limit_concurrency=16,proxy_headers=False)





