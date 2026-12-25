"""One synthetic exercise per launch. No outbound telephony."""
import os, re, secrets, subprocess, sys, time, uuid
from pathlib import Path
from urllib.parse import parse_qsl
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
LIB = [str(ROOT/p) for p in ('.','runtime/twilio-deps','runtime/retell-desktop-deps','runtime/p02-deps','runtime/monitor-deps')]
if __name__ == '__main__':
    os.chdir(ROOT)
    sys.path[:0] = LIB
import httpx
from fastapi import FastAPI, Request, Response, BackgroundTasks
from twilio.request_validator import RequestValidator, get_signature_algorithm
from starlette.datastructures import FormData
from src.retell_review import review_event

STEPS = [
    ('Fenmere automated practice only. No orders. Which filter?', r'filter (15|fifteen)'),
    ('Filter one five. How many units?', r'(15|fifteen) each'),
    ('Fifteen units of filter one five. What quantity correction?', r'change (the )?quantity to (50|fifty) each'),
    ('Fifty units of filter one five. Say yes please send it for operator review, or cancel.',
     r'yes please send it for operator review'),
]

def deliver(ticket, mode):
    try:
        with httpx.Client(base_url='http://127.0.0.1:8765/',trust_env=False,timeout=4) as client:
            if client.get('health').raise_for_status().json()!=dict(db=1,mode='FIXTURE'):
                raise ValueError()
            client.headers['X-Lab-Key']=Path('runtime/caller.key').read_text().strip()
            event=review_event(ticket,dict(name='request_rfq_review',args=dict(sku='F15',quantity=50,unit='each')),
                lambda sku:client.get('v1/search_product',params={'sku':sku}).raise_for_status().json(),'Twilio')
            state=client.post('v1/turn',json=event).raise_for_status().json()
            if (state['ticket'],state['rev'],state['fields'],state['status'])!=(str(ticket),1,None,'callback'):
                raise ValueError()
        receipt=Path('runtime',mode+'.ticket')
        with receipt.open('x') as f:
            f.write(str(ticket))
        subprocess.run([sys.executable,'-s','tests/p02.py',str(Path.home()/'AppData/Local/P02Second/app'),
                        '--exercise','--'+mode,'F15','50','each'],check=True,timeout=45,
                       env=dict(os.environ,PYTHONPATH=os.pathsep.join(LIB)))
        archive=receipt.with_suffix('.'+ticket.hex+'.done')
        if archive.exists() and archive.read_bytes()==receipt.read_bytes():
            receipt.unlink()
        else:
            receipt.rename(archive)
        print('P02 sandbox verified',flush=True)
    except Exception:
        print('STOP: check Gateway and pending sandbox receipt before retry',flush=True)
        if mode=='twilio-local': raise

def make_app(base,path,token,caller,number,send,*,outbound=False):
    app=FastAPI(openapi_url=None,docs_url=None,redoc_url=None)
    expected=(number,caller,'outbound-api') if outbound else (caller,number,'inbound')
    def trace(message):
        if outbound:
            print(message,flush=True)
    validator=RequestValidator(token)
    expires=time.monotonic()+900
    cache={}
    active=None
    done=False

    @app.post(path+'/{step}')
    async def voice(step:str,request:Request,tasks:BackgroundTasks):
        nonlocal active,done
        deny=Response(status_code=403)
        trace('Webhook received')
        if time.monotonic()>expires or request.url.query or step not in list('01234'):
            return deny
        if request.headers.get('content-type','').split(';')[0]!='application/x-www-form-urlencoded':
            return deny
        body=bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>16384: return deny
            body.extend(chunk)
        try:
            fields=parse_qsl(body.decode(),keep_blank_values=True,strict_parsing=True,max_num_fields=100)
        except ValueError:
            return deny
        data=FormData(fields)
        signatures=request.headers.getlist('X-Twilio-Signature')
        settings=request.headers.getlist('X-Twilio-Webhooks-Signature-Settings')
        if not signatures:
            trace('Signature header absent')
            return deny
        if len(signatures)!=1 or ',' in signatures[0]:
            trace('Multiple signature values')
            return deny
        if not signatures[0].strip():
            trace('Signature header empty')
            return deny
        if len(settings)>1:
            trace('Multiple signature settings headers')
            return deny
        if settings and any(part.strip().startswith('key=') for part in settings[0].split(',')):
            trace('Shared webhook key required instead of account token')
            return deny
        algorithm=get_signature_algorithm(settings[0] if settings else '')
        if not validator.validate(base+path+'/'+step,data,signatures[0],algorithm=algorithm):
            trace('Signature mismatch on signed form')
            return deny
        if any(len(data.getlist(k))>1 for k in ('CallSid','AccountSid','From','To','Direction','SpeechResult')):
            trace('Ambiguous call fields')
            return deny
        call=data.get('CallSid','')
        if (not re.fullmatch('CA[0-9a-fA-F]{32}',call) or active not in (None,call)
            or (data.get('From'),data.get('To'),data.get('Direction'))!=expected):
            trace('Call identity or direction rejected')
            return deny
        if step in cache: return Response(cache[step],media_type='text/xml')
        n=int(step)
        if done or n!=len(cache): return deny
        trace('Accepted step '+step)
        active=call
        words=' '.join(re.sub('[.,!?]',' ',data.get('SpeechResult','').lower()).split())
        if n and not re.fullmatch(STEPS[n-1][1],words):
            done=True
            xml='<Say>Practice stopped. Nothing submitted.</Say>'
        elif n==len(STEPS):
            done=True
            tasks.add_task(send)
            xml='<Say>Practice ended. Check the sandbox for the result. No order placed.</Say>'
        else:
            action=escape(base+path+'/'+str(n+1))
            xml=(f'<Gather input="speech" action="{action}" method="POST" timeout="5" speechTimeout="auto" actionOnEmptyResult="true">'
                 f'<Say>{STEPS[n][0]}</Say></Gather>')
        cache[step]='<Response>'+xml+'</Response>'
        return Response(cache[step],media_type='text/xml')
    return app

if __name__=='__main__':
    import uvicorn
    from src.key_prompt import ask_key
    if not __debug__ or Path('runtime/twilio-trial.ticket').exists():
        sys.exit('Check pending transfer')
    base=input('Approved dedicated HTTPS origin: ').strip()
    if not re.fullmatch(r'https://[a-z0-9-]+\.trycloudflare\.com',base): sys.exit('Invalid origin')
    caller,number,token=[ask_key(x) for x in ('Verified caller +country','Trial number +country','Twilio Auth Token')]
    if caller==number or not all(re.fullmatch(r'\+[1-9]\d{7,14}',s or '') for s in (caller,number)) or not re.fullmatch('[a-fA-F0-9]{32}',token or ''):
        sys.exit('Invalid input')
    path='/voice/'+secrets.token_hex(16)
    ticket=uuid.uuid5(uuid.NAMESPACE_URL,'fenmere:trial:'+secrets.token_hex(32))
    outbound=sys.argv[1:]==['--outbound']
    app=make_app(base,path,token,caller,number,lambda:deliver(ticket,'twilio-trial'),outbound=outbound)
    print('POST (15 minutes, one call)',base+path+'/0',flush=True)
    uvicorn.run(app,host='127.0.0.1',port=8774,access_log=False,proxy_headers=False,log_level='critical')


