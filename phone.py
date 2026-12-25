"""Local Android test over adb reverse. No ledger, provider, or file uploads."""
import lab, uvicorn, time, secrets, json, base64, hmac, subprocess, sys, threading
from fastapi import FastAPI,Request
from fastapi.responses import Response,JSONResponse
from starlette.concurrency import run_in_threadpool
from src.dialogue import project
app=FastAPI(openapi_url=None,docs_url=None,redoc_url=None)
assets={'/':('device.html','text/html'),'/desk.css':('desk.css','text/css'),'/device.js':('device.js','text/javascript'),
'/talk':('talk.html','text/html'),'/talk.js':('talk.js','text/javascript'),'/capture.js':('capture.js','text/javascript')}
key=secrets.token_bytes(32)
slot=threading.BoundedSemaphore(1)
def pack(state):
    payload=json.dumps(state,separators=(',',':')).encode()
    return base64.urlsafe_b64encode(hmac.digest(key,payload,'sha256')+payload).decode()
def unpack(token):
    if not token:return {'turn':0}
    raw=base64.urlsafe_b64decode(token)
    if not hmac.compare_digest(raw[:32],hmac.digest(key,raw[32:],'sha256')):raise ValueError
    s=json.loads(raw[32:])
    if s['until']<time.time() or s['turn']>=10 or s['phase'] in ('callback','cancelled','review'):raise ValueError
    return s
def worker(mode,body):
    return subprocess.run([sys.executable,'src/voice.py',mode],input=body,stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,timeout=7,check=True).stdout
def respond(raw,state):
    if not slot.acquire(False):return Response(status_code=429)
    try:
        readback=state.get('phase')=='readback'
        decoded=json.loads(worker('readback' if readback else 'dialog',raw))
        heard=decoded['heard']
        retry=readback and not heard and decoded.get('reason') not in ('catalog_unverified','quantity_unverified')
        if retry:
            state['prompt']='Please repeat yes correct, or say no to make a correction.'
        else:
            project(state,'yes' if heard=='yes correct' else heard,decoded.get('reason',''))
        if not retry and state['phase']=='readback':
            state['prompt']=state['prompt'].replace('Say yes for desk review or correct a field.', 'Say yes correct to finish this practice, or change a field.')
        phase=state['phase']
        prompt={'review':'Simulation complete. No request was submitted.',
                'callback':'This test has stopped. No callback was requested.'}.get(phase,state['prompt'])
        state.update(turn=state['turn']+1,until=int(time.time())+180)
        token=pack({k:state[k] for k in ('turn','until','phase','slots')})
        audio=worker('tts',prompt.encode())
        return JSONResponse(dict(context=token,heard=heard,prompt=prompt,phase=phase,turn=state['turn'],retry=retry,
            reason=decoded.get('reason') if retry else '',slots=state['slots'] if phase=='readback' else None,
            sound=base64.b64encode(audio).decode()))
    except (ValueError,subprocess.SubprocessError):return Response(status_code=422)
    finally:slot.release()
@app.middleware('http')
async def guard(req:Request,call):
    host=req.headers.get('host')
    path=req.url.path
    if host not in ('localhost:8771','127.0.0.1:8771'):return Response(status_code=403)
    if req.method=='GET' and path in assets:
        name,mime=assets[path]
        out=Response((lab.ROOT/'src'/name).read_bytes(),media_type=mime)
    elif req.method=='POST' and path=='/practice/example':
        if req.headers.get('origin')!='http://'+host or req.headers.get('x-practice')!='1' or req.headers.get('content-length')!='0':
            return Response(status_code=403)
        # Fixed fictitious prompt, never accepted by the business gateway.
        out=JSONResponse({'context':pack(dict(turn=4,until=int(time.time())+180,phase='readback',
            slots=dict(sku='F15',quantity=50,unit='each')))})
    elif req.method=='POST' and path=='/practice':
        h=req.headers
        if h.get('origin')!='http://'+host or h.get('x-practice')!='1' or 'transfer-encoding' in h:return Response(status_code=403)
        if not h.get('content-length','').isdigit() or int(h['content-length'])>256044:return Response(status_code=413)
        if h.get('content-type')!='audio/wav':return Response(status_code=415)
        token=h.get('x-context','')
        if len(token)>512:return Response(status_code=400)
        try:state=unpack(token)
        except ValueError:return Response(status_code=409)
        data=await req.body()
        if data[:4]!=b'RIFF' or data[8:16]!=b'WAVEfmt ' or data[36:40]!=b'data':return Response(status_code=422)
        out=await run_in_threadpool(respond,data,state)
    else:return Response(status_code=403)
    connect="'self'" if path=='/talk' else "'none'"
    out.headers.update({'Content-Security-Policy':f"default-src 'self'; connect-src {connect}; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        'Permissions-Policy':'microphone=(self), camera=(), geolocation=()',
        'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    return out
if __name__=='__main__':
    uvicorn.run(app,host='127.0.0.1',port=8771,access_log=False,proxy_headers=False,limit_concurrency=8)

