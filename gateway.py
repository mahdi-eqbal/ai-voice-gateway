import lab, os, re, secrets, json, hashlib, subprocess, sys, threading, base64
from pathlib import Path
from uuid import UUID,uuid4,uuid5
from typing import Literal
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import FileResponse,Response
from pydantic import BaseModel,Field,ConfigDict
from psycopg.types.json import Jsonb
from src.voice import catalog
from src.dialogue import project,advance,holds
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
    if req.method=='POST' and not keys.get(req.headers.get('x-lab-key')):
        if req.url.path not in ('/guest/request','/guest/voice') or not req.headers.get('x-demo-token'):
            return Response(status_code=403)
    if int(req.headers.get('content-length','0'))>(384044 if req.url.path in ('/v1/audio','/guest/voice') else 4096):
        return Response(status_code=413)
    out=await call(req)
    out.headers['Cache-Control']='no-store'
    out.headers['Content-Security-Policy']="default-src 'self'; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'"
    if req.url.path=='/device':out.headers['Content-Security-Policy'] += "; connect-src 'none'; form-action 'none'"
    return out
@app.get('/')
def home():return FileResponse('src/index.html')
@app.get('/guest')
def guest_page():return FileResponse('src/guest.html')
@app.get('/guest.js')
def guest_script():return FileResponse('src/guest.js',media_type='application/javascript')
@app.get('/live.js')
def live_script():return FileResponse('src/live.js',media_type='application/javascript')
@app.get('/wav.js')
def wav_script():return FileResponse('src/wav.js',media_type='application/javascript')
@app.get('/guest.css')
def guest_style():return FileResponse('src/guest.css',media_type='text/css')
@app.get('/guest/sample/{index}')
def guest_sample(index:int):
    require(index in (0,1,2,3,5),404)
    sample=Path(f'runtime/dialog{index}.wav')
    require(sample.is_file(),404)
    return FileResponse(sample,media_type='audio/wav')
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
    action:Literal['draft','edit','confirm','verify','approve','human','ack','cancel']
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
    allowed={'caller':{'draft','confirm','human','cancel'},'desk':{'edit','approve','ack'},'verifier':{'verify'}}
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
        if a=='cancel':
            require(row and not t.media and not t.text and t.binding and t.binding==state.get('binding'),409)
            state=dict(ticket=str(t.ticket),rev=state['rev'],status='cancelled',phase='cancelled',
                       owner=None,fields=None,slots={},prompt='Request cancelled. No order has been placed.')
        elif a in ('draft','edit','human'):
            require(a!='edit' or row,409)
            held=state.get('review_reason') in holds
            if held and user=='caller':
                require(a=='draft' and t.media,409)
            state.pop('review_reason',None)
            text=t.text
            interactive=False
            if t.media:
                require(a=='draft' and not text,422)
                result=db.execute('select result from media_v1 where id=%s and actor=%s',(t.media,user)).fetchone()
                require(result and result[0],404)
                interactive=result[0].get('dialog',False)
                if held:
                    require(interactive and result[0].get('heard')=='cancel',409)
                reason=result[0].get('reason','')
                if reason in holds:
                    state['review_reason']=reason
                if interactive:
                    require(result[0]['heard']=='cancel' or before not in ('confirmed','verified','acknowledged'),409)
                    text=project(state,result[0]['heard'],reason)
                    if result[0].get('demo_mode')=='rehearse':
                        state['sample_replay']=True
                else:
                    text='' if reason in holds else result[0]['text']
            if not interactive:
                for key in ('slots','phase','prompt'):state.pop(key,None)
            fields=parse(text) if a!='human' else None
            if held and a=='edit':
                require(fields,422)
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
@app.post('/v1/invite')
def invite(user=Depends(actor)):
    require(user=='desk')
    token=secrets.token_urlsafe(32)
    with lab.connect() as db:
        db.execute('delete from demo_invites where expires<=now()')
        db.execute('insert into demo_invites(token_hash,ticket) values(%s,%s)',
                   (digest(token.encode()),uuid4()))
    return {'link':'/guest#'+token,'invitation':digest(token.encode())}

@app.post('/v1/invite/{invitation}/revoke')
def revoke_invitation(invitation:str,user=Depends(actor)):
    require(user=='desk')
    require(re.fullmatch(r'[0-9a-f]{64}',invitation),422)
    with lab.connect() as db:
        db.execute('update demo_invites set expires=now(),voice_state=null where token_hash=%s and expires>now()',(invitation,))
    return {'active':False}

@app.get('/v1/invitations')
def invitations(user=Depends(actor)):
    require(user=='desk')
    with lab.connect() as db:
        return [dict(invitation=i,reference=t.hex[:10],expires=e) for i,t,e in
                db.execute('select token_hash,ticket,expires from demo_invites where expires>now() order by expires desc')]

class GuestChoice(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action:Literal['submit','confirm','callback','message','listen','rehearse','voice_review','cancel']
    revision:int=Field(strict=True,ge=0,le=10000)
    turn:int|None=Field(default=None,strict=True,ge=1,le=12)
    sku:Literal['F15','F50','V20']|None=None
    quantity:int|None=Field(default=None,strict=True,ge=1,le=99)

def guest_ticket(db,request):
    token=request.headers.get('x-demo-token','')
    require(re.fullmatch(r'[A-Za-z0-9_-]{43}',token))
    row=db.execute('select ticket from demo_invites where token_hash=%s and expires>now() for update',
                   (digest(token.encode()),)).fetchone()
    require(row)
    return row[0]

def guest_state(db,ticket):
    row=db.execute('select result from events_v1 where ticket=%s order by rev desc limit 1',
                   (ticket,)).fetchone()
    return row[0] if row else {'rev':0,'status':'new'}

def guest_view(state):
    fields=state.get('fields') or {}
    if state['status']=='callback' and not fields:
        proposal=re.fullmatch(r'Guest voice proposal for review: (F15|F50|V20) x (1|2|15|50) each',state.get('source') or '')
        if proposal:
            fields=dict(sku=proposal[1],quantity=int(proposal[2]))
    return dict(reference=state.get('ticket','').replace('-','')[:10],revision=state['rev'],
                phase=state.get('phase'),prompt=state.get('prompt'),
                voice=bool(state.get('media')),sample_replay=bool(state.get('sample_replay')),
                status=state['status'],sku=fields.get('sku'),quantity=fields.get('quantity'))

@app.get('/guest/request')
def guest_progress(request:Request):
    with lab.connect() as db:
        return guest_view(guest_state(db,guest_ticket(db,request)))

@app.post('/guest/voice')
async def guest_voice(request:Request,turn:int=0):
    from fastapi.concurrency import run_in_threadpool
    require(os.getenv('INTAKE','on')=='on',503)
    require(request.headers.get('content-type')=='audio/wav',415)
    units=request.query_params.get('units')
    guided=request.query_params.get('guided')
    require(guided in (None,'1') and not (guided and units),422)
    require(0<=turn<=12 and set(request.query_params)<= {'turn','units','guided'} and
            (units is None or (units=='1' and turn==0)),422)
    raw=await request.body()
    require(6444<=len(raw)<=256044,422)
    def decode_turn():
        with lab.connect() as db:
            ticket=guest_ticket(db,request)
            require(guest_state(db,ticket)['status']=='new',409)
            count,previous=db.execute('select voice_turns,voice_state from demo_invites where ticket=%s',(ticket,)).fetchone()
            if turn:
                require(turn==count and previous and previous['phase'] not in ('callback','cancelled','review'),409)
                require(bool(previous.get('guided'))==bool(guided),409)
            else:
                previous={}
            row=db.execute('''update demo_invites set voice_turns=voice_turns+1,voice_state=null
                where ticket=%s and voice_turns<12 returning voice_turns''',(ticket,)).fetchone()
            require(row,429)
        if units:
            hint=json.loads(worker('units',raw))
            return dict(turn=row[0],remaining=12-row[0],hint=hint,slots={},phase='retry',
                        prompt='Check the quantity.',audio=None)
        if guided:
            from src.dialogue import guided_turn
            slots_next,step,prompt=guided_turn(previous,json.loads(worker('guided',raw)))
            result={}
        else:
            result=json.loads(worker('dialog',raw))
            slots_next,step,prompt=advance(previous,result.get('heard',''),result.get('reason',''))
        if step=='retry' and previous.get('phase')=='retry':
            slots_next,step={},'callback'
        if step=='review':prompt='Check the details on screen before sending for review.'
        if step=='callback':prompt=(holds[result['reason']].title()+' unverified. ' if result.get('reason') in holds else '')+'Select Ask an operator to send a request.'
        try:
            audio=base64.b64encode(worker('tts',prompt.encode())).decode('ascii')
        except HTTPException:
            audio=None
        with lab.connect() as db:
            require(guest_ticket(db,request)==ticket and guest_state(db,ticket)['status']=='new',409)
            saved=db.execute('''update demo_invites set voice_state=%s
                where ticket=%s and voice_turns=%s returning ticket''',
                (Jsonb(dict(slots=slots_next,phase=step,guided=bool(guided))),ticket,row[0])).fetchone()
            require(saved,409)
        return {'turn':row[0],'slots':slots_next,'phase':step,'prompt':prompt,'remaining':12-row[0],'audio':audio}
    return await run_in_threadpool(decode_turn)

def deadlines(db):
    late,soon,at=db.execute("""select count(*) filter(where overdue),
        count(*) filter(where not overdue and due<=now()+interval '15 minutes'),now()
        from desk_open_v1 where due is not null""").fetchone()
    return dict(late=late,soon=soon,at=at)

@app.get('/v1/deadlines')
def desk_deadlines(user=Depends(actor)):
    require(user=='desk')
    with lab.connect() as db:
        return deadlines(db)

def voicemail_index(db):
    if not db.execute("select to_regclass('mailbox_v1')").fetchone()[0]:
        return {}
    mail={uuid5(event,'voicemail.v1'):(status,due,late) for event,status,due,late in db.execute(
        "select id,status,due,due<=now() from mailbox_v1 where status in ('manual','delivered')")}
    result={}
    for ticket,status,team,deadline,overdue in db.execute("""
        select distinct on(e.ticket) e.ticket,e.result->>'status',t.team,t.due,t.overdue
        from events_v1 e left join desk_open_v1 t using(ticket)
        where e.ticket=any(%s::uuid[]) order by e.ticket,e.rev desc""",(list(mail),)):
        origin,due,late=mail[ticket]
        review=status in ('callback','acknowledged','audio_hold')
        if team:
            due,late=deadline,overdue
        result[str(ticket)]=dict(manual=origin=='manual',review=review,
            due=due if review else None,overdue=bool(review and late),unassigned=review and not team)
    return result

@app.get('/v1/dashboard')
def dashboard(user=Depends(actor)):
    require(user=='desk')
    from commercial import scenarios,estimate
    estimates=[]
    for row in scenarios:
        name,n,d,p,m,r,w,f,v=row
        estimates.append(dict(name=name,calls=n,minutes=d,rate=v,fixed=f,
            cost=round(f+n*d*v,2),net=estimate(row)['net_gbp'],
            conservative=estimate(row,.5,1)['net_gbp']))
    with lab.connect() as db:
        db.execute('set transaction isolation level repeatable read read only')
        rows=db.execute("""with latest as (
            select distinct on(ticket) ticket,result,created from events_v1 order by ticket,rev desc)
            select result->>'status',count(*),count(*) filter(where created>=now()-interval '24 hours')
            from latest group by 1""").fetchall()
        response=db.execute("""with first_hold as (
            select ticket,min(rev) rev from events_v1
            where result->>'status' in ('callback','audio_hold') group by ticket
        ), timings as (
            select h.ticket,h.created started,min(e.created) answered
            from first_hold f join events_v1 h using(ticket,rev)
            left join events_v1 e on e.ticket=h.ticket and e.rev>h.rev
                and e.actor='desk' and e.action in ('ack','edit')
            group by h.ticket,h.created)
            select count(*),count(answered),
                percentile_cont(0.5) within group(order by extract(epoch from answered-started))
            from timings""").fetchone()
        invites=db.execute('select count(*) from demo_invites where expires>now()').fetchone()[0]
        mailbox=None
        if db.execute("select to_regclass('mailbox_v1')").fetchone()[0]:
            counts=db.execute("""select count(*) filter(where status='ready'),
                count(*) filter(where status='processing' and until_at>now()),
                count(*) filter(where status='processing' and (until_at is null or until_at<=now())),
                count(*) filter(where status='manual'),
                count(*) filter(where status in ('ready','processing') and due<=now()),
                count(*) filter(where status='delivered') from mailbox_v1""").fetchone()
            mailbox=dict(zip(('ready','processing','stalled','manual','overdue','delivered'),counts))
            messages=voicemail_index(db)
            for metric in ('review','overdue','unassigned'):
                mailbox['desk_'+metric]=sum(m[metric] for m in messages.values())
            mailbox['watching']=db.execute("""select exists(select 1 from pg_locks
                where locktype='advisory' and database=(select oid from pg_database where datname=current_database())
                and classid=0 and objid=876502 and objsubid=1 and granted)""").fetchone()[0]
        receipts=None
        if db.execute("select to_regclass('p02_v1')").fetchone()[0]:
            ledger=receipt_index(db)
            saved=sum(x['state']=='received' for x in ledger.values())
            receipts=(saved,len(ledger)-saved)
        alerts=deadlines(db)
        tasks=db.execute("""select count(team),count(*) filter(where overdue),
            count(*) filter(where team is null) from desk_open_v1""").fetchone()
        teams=db.execute("""select team,count(*),count(*) filter(where overdue),min(due)
            from desk_open_v1 where team is not null group by team order by team""").fetchall()
    return {'deadlines':alerts,'teams':[dict(zip(('team','open','late','first_due'),row)) for row in teams],
            'tasks':dict(zip(('assigned','overdue','unassigned'),tasks)),
            'desk_response':dict(zip(('referred','answered','median_seconds'),response)),
            'statuses':{k:n for k,n,_ in rows},'recent':sum(n for _,_,n in rows),
            'invites':invites,'receipts':receipts,'mailbox':mailbox,'estimates':estimates}

@app.post('/guest/request')
def guest_submit(choice:GuestChoice,request:Request):
    with lab.connect() as db:
        ticket=guest_ticket(db,request)
        state=guest_state(db,ticket)
        require(choice.revision==state['rev'],409)
        require(choice.action=='voice_review' or 'turn' not in choice.model_fields_set,422)
        if choice.action in ('submit','voice_review'):
            require(choice.sku in catalog and choice.quantity is not None,422)
        else:
            require(not choice.model_fields_set.intersection({'sku','quantity'}),422)
        if choice.action=='cancel':
            require(state['status'] not in ('new','cancelled','approved_fixture'),409)
            event=Turn(ticket=ticket,event=uuid4(),previous=choice.revision,
                       action='cancel',binding=state['binding'])
            return guest_view(apply_turn(event,'caller',db))
        if choice.action in ('message','listen','rehearse'):
            dialog=choice.action!='message'
            clips=(0,1,2,3,5)
            if dialog:
                require(choice.revision<len(clips),409)
                if choice.revision:
                    require(state.get('media') and state.get('phase') in ('product','quantity','readback'),409)
                    prior=db.execute("select result->>'demo_mode' from media_v1 where id=%s",(UUID(state['media']),)).fetchone()
                    require(prior and prior[0]==choice.action,409)
                sample=Path(f'runtime/dialog{clips[choice.revision]}.wav')
            else:
                require(state['status']=='new',409)
                sample=Path('runtime/clip0.wav')
            require(sample.is_file(),503)
            raw=sample.read_bytes()
            require(len(raw)<=384044,413)
            try:
                if choice.action=='rehearse':
                    saved=json.loads(Path('evidence/dialog.json').read_text())[clips[choice.revision]]
                    require(saved['sha']==digest(raw),409)
                    result={'heard':saved['heard'],'text':'','decision':'recorded sample'}
                else:
                    result=json.loads(worker('dialog' if dialog else 'decode',raw))
                if dialog:
                    expected=json.loads(Path('fixtures/dialog.json').read_text())[clips[choice.revision]][0]
                    if result.get('heard')==expected:
                        result['dialog']=True
                    else:
                        result['text']=''
            except HTTPException as error:
                if error.status_code!=422:raise
                result={'text':'','error':'manual triage'}
            result['demo_mode']=choice.action
            media=uuid4()
            db.execute("insert into media_v1 values(%s,'caller',%s,%s,%s,now())",
                       (media,digest(raw),raw,Jsonb(result)))
            event=Turn(ticket=ticket,event=uuid4(),previous=choice.revision,action='draft',media=media)
            return guest_view(apply_turn(event,'caller',db))
        if choice.action=='confirm':
            require(state['status']=='validated',409)
            action,text='confirm','yes'
        else:
            require(state['status']=='new',409)
            if choice.action=='voice_review':
                require(choice.sku in catalog and choice.quantity in (1,2,15,50),422)
                count,voice=db.execute('select voice_turns,voice_state from demo_invites where ticket=%s',(ticket,)).fetchone()
                require(choice.turn==count and voice and voice['phase']=='review' and
                        voice['slots']==dict(sku=choice.sku,quantity=choice.quantity,unit='each'),409)
                db.execute('update demo_invites set voice_state=null where ticket=%s',(ticket,))
                action,text='human',f'Guest voice proposal for review: {choice.sku} x {choice.quantity} each'
            elif choice.action=='submit':
                require(choice.sku in catalog,422)
                action,text='draft',f'quote {choice.sku} {choice.quantity} each'
            else:
                action,text='human','Demo: operator assistance'
        event=Turn(ticket=ticket,event=uuid4(),previous=choice.revision,
                   action=action,text=text,binding=state.get('binding',''))
        return guest_view(apply_turn(event,'caller',db))

@app.get('/v1/status/{ticket}')
def status(ticket:UUID,user=Depends(actor)):
    with lab.connect() as db:
        row=db.execute('select result from events_v1 where ticket=%s order by rev desc limit 1',(ticket,)).fetchone()
        require(row,404)
        return row[0]
def classify_receipt(ticket,artifact,fp,case,copies):
    from src.handoff import encode
    try:
        if (copies==1 and case and case.strip() and artifact['ticket']==str(ticket)
                and digest(encode(artifact))==fp):
            return {'state':'received','case':case}
    except (KeyError,ValueError,TypeError,AttributeError):
        pass
    return {'state':'reconcile'}

def receipt_index(db):
    if not db.execute("select to_regclass('p02_v1')").fetchone()[0]:
        return {}
    rows=db.execute("""select p.ticket,e.result,p.digest,p.receipt,count(*) over(partition by p.receipt)
        from p02_v1 p left join lateral (select result from events_v1
        where ticket=p.ticket order by rev desc limit 1) e on true""")
    return {str(row[0]):classify_receipt(*row) for row in rows}

@app.get('/v1/review-receipt/{ticket}')
def review_receipt(ticket:UUID,user=Depends(actor)):
    require(user=='desk')
    with lab.connect() as db:
        row=db.execute("select result from events_v1 where ticket=%s and action='approve'",(ticket,)).fetchone()
        require(row,404)
        return receipt_index(db).get(str(ticket),{'state':'local'})

@app.get('/v1/history/{ticket}')
def history(ticket:UUID,user=Depends(actor)):
    require(user=='desk')
    with lab.connect() as db:
        events=db.execute('''select e.rev,e.action,e.result->>'phase',e.result->>'media',
            m.result->>'heard',e.result->>'source',e.result->>'prompt',e.result->>'review_reason',e.actor,e.created
            from events_v1 e left join media_v1 m on m.id::text=e.result->>'media'
            where e.ticket=%s order by e.rev limit 100''',(ticket,)).fetchall()
        require(events,404)
        return [dict(zip(('rev','action','phase','media','heard','source','prompt','review_reason','actor','created'),r)) for r in events]
class DeskTask(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    account:Literal['LAB-001','LAB-002','LAB-003']|None=None
    rev:int=Field(ge=1)
    version:int=Field(ge=0)
    team:Literal['Sales','Technical','Service']
    task:Literal['Check product','Clarify quantity','Review request','Check callback']
    minutes:Literal[15,60,240,1440]

@app.post('/v1/tasks/{ticket}')
def schedule(ticket:UUID,change:DeskTask,user=Depends(actor)):
    require(user=='desk')
    require(os.getenv('REVIEW','on')=='on',503)
    with lab.connect() as db:
        db.execute('select pg_advisory_xact_lock(876501)')
        row=db.execute('select rev,result from events_v1 where ticket=%s order by rev desc limit 1',(ticket,)).fetchone()
        require(row,404)
        require(row[0]==change.rev and row[1]['status'] not in ('approved_fixture','cancelled'),409)
        version=db.execute('select coalesce(max(version),0) from desk_tasks_v1 where ticket=%s',(ticket,)).fetchone()[0]
        require(version==change.version,409)
        db.execute("""insert into desk_tasks_v1(ticket,version,rev,team,task,due,account)
            values(%s,%s,%s,%s,%s,clock_timestamp()+make_interval(mins=>%s),%s)""",
            (ticket,version+1,change.rev,change.team,change.task,change.minutes,change.account))
        return {'version':version+1}

@app.get('/v1/tasks/{ticket}')
def task_history(ticket:UUID,user=Depends(actor)):
    require(user=='desk')
    with lab.connect() as db:
        return [dict(zip(('version','rev','team','task','due','created','account'),row)) for row in db.execute(
            'select version,rev,team,task,due,created,account from desk_tasks_v1 where ticket=%s order by version desc',(ticket,))]

@app.get('/v1/queue')
def queue(request:Request,user=Depends(actor)):
    require(user!='caller')
    with lab.connect() as db:
        if request.headers.get('x-queue-view')=='index':
            db.execute('set transaction isolation level repeatable read read only')
            ledger=receipt_index(db) if user=='desk' else {}
            mail=voicemail_index(db) if user=='desk' else {}
            phones={str(k):dict(outcome=o,route=p) for k,o,p in db.execute(
                'select ticket,outcome,route from phone_fixture_v1 where ticket is not null'
            )} if user=='desk' else {}
            keys=('ticket','rev','status','fields','source','owner','sample_replay','media','binding','review_reason')
            rows=db.execute("""select result,to_jsonb(t)||jsonb_build_object('soon',
                not t.overdue and t.due<=now()+interval '15 minutes'),a.account from (select distinct on(ticket) result,id,ticket
                from events_v1 order by ticket,id desc) q left join desk_open_v1 t using(ticket)
                left join (select distinct on(ticket) ticket,account from desk_tasks_v1 order by ticket,version desc) a using(ticket)
                order by id desc""")
            items=[]
            for r,t,account in rows:
                item={k:r[k] for k in keys if k in r}
                if user=='desk':
                    item.update(followup=t,account=account)
                    if r['ticket'] in phones:
                        item['phone']=phones[r['ticket']]
                    if r['ticket'] in mail:
                        item['voicemail']=mail[r['ticket']]
                    if r['ticket'] in ledger or r['status']=='approved_fixture':
                        item['handoff']=ledger.get(r['ticket'],{'state':'local'})
                items.append(item)
            return items
        return [r[0] for r in db.execute('select result from (select distinct on(ticket) result,id,ticket from events_v1 order by ticket,id desc) q order by id desc limit 100')]
slots=threading.BoundedSemaphore(2)
def worker(mode,raw):
    require(slots.acquire(False),429)
    try:
        return subprocess.run([sys.executable,'src/voice.py',mode],input=raw,stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,timeout=8,check=True,env={**os.environ,'PYTHONPATH':os.pathsep.join(
                str(lab.ROOT/p) for p in ('runtime/voice-deps','.','.deps'))}).stdout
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
        if s.get('review_reason') in holds:
            message=holds[s['review_reason']].title()+' unverified. Please check the product code and quantity with the desk.'
        elif s.get('prompt'):message=s['prompt']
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





