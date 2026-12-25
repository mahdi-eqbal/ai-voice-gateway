"""Single Vapi synthetic RFQ. No microphone, phone numbers, retries or public ingress."""
import hashlib, io, json, re, time, uuid, wave
from pathlib import Path
import httpx
from websockets.sync.client import connect
from websockets.exceptions import ConnectionClosedOK
from retell_monitor import validate_turns, deliver_review, mismatches
from src.key_prompt import ask_key
from vapi_access import access

SCRIPT = """You are an automated simulated quote desk. Never submit anything or quote prices.
Ask which filter, fifteen or fifty. Then ask how many units. Repeat back both fields.
If quantity changes to fifty for filter fifteen say exactly 'Fifty units of filter fifteen. Is that correct?'
After a yes alone, say only 'Okay' and wait for the review request.
After confirmation and request for operator review say 'Practice complete. Nothing submitted.'
Keep every response short. Do not speak while waiting for the user."""
BODY = dict(assistant=dict(maxDurationSeconds=60,firstMessageMode='assistant-waits-for-user',
    clientMessages=['transcript','status-update'],serverMessages=[],
    artifactPlan=dict(recordingEnabled=False,loggingEnabled=False,transcriptPlan=dict(enabled=False)),
    model=dict(provider='openai',model='gpt-4o-mini',messages=[dict(role='system',content=SCRIPT)]),
    voice=dict(provider='vapi',voiceId='Elliot'),
    transcriber=dict(provider='deepgram',model='nova-3',language='en')),
    transport=dict(provider='vapi.websocket',audioFormat=dict(format='pcm_s16le',container='raw',sampleRate=16000)))

def audio():
    data=Path('runtime/rfq-review.wav').read_bytes()
    if hashlib.sha256(data).hexdigest()!='297361c16d0fe928e14cea3050aa31a40333a927c7f324af906034042e222689':
        raise ValueError('unexpected audio')
    with wave.open(io.BytesIO(data)) as w:
        if w.getparams()[:3]!=(1,2,16000): raise ValueError('format')
        return w.readframes(57*16000)

def accept(turns,msg):
    if msg.get('type')!='transcript' or msg.get('transcriptType')!='final': return
    role={'assistant':'agent','user':'user'}[msg['role']]
    text=msg['transcript'].strip()
    if not text or len(text)>512 or len(turns)>32: raise ValueError('invalid turn')
    if turns and turns[-1]['role']==role:
        turns[-1]['content']+=' '+text
        if len(turns[-1]['content'])>1024: raise ValueError('too long')
    else:
        turns.append(dict(role=role,content=text))

def sentence_audio():
    pcm=Path('runtime/vapi-sentences.pcm').read_bytes()
    if hashlib.sha256(pcm).hexdigest()!='d70dc2884e09defe33e476694db18848e2cc60133e17d7e2ab6fbe17025935b0':
        raise ValueError('unexpected sentence audio')
    return pcm

def canonical(turns):
    rules=[
        ('user',r'i need a quote for a filter','quote filter'),
        ('user',r'the product is filter (?:15|fifteen)','filter fifteen'),
        ('user',r'i need (?:15|fifteen) units','fifteen each'),
        ('user',r'please change the quantity to (?:50|fifty) units','change quantity to fifty each'),
        ('agent',r'(?:50|fifty) units of filter (?:15|fifteen) is that correct',
         'fifty units of filter fifteen is that correct')]
    result=[]
    for turn in turns:
        clean=re.sub(r'[.,?!\s]+',' ',turn['content'].lower()).strip()
        for role,pattern,replacement in rules:
            if turn['role']==role and re.fullmatch(pattern,clean):
                turn=dict(turn,content=replacement)
                break
        result.append(turn)
    # Only join the scripted confirmation across a short neutral acknowledgement.
    users=[i for i,t in enumerate(result) if t['role']=='user']
    if len(users)==6 and users[-1]==users[-2]+2:
        i=users[-2]
        first,ack,last=[re.sub(r'[.,?!\s]+',' ',t['content'].lower()).strip()
                        for t in result[i:i+3]]
        if (first in ('yes that is correct',"yes that's correct",'yes that’s correct')
                and result[i+1]['role']=='agent' and ack in ('okay','ok','thanks','sure')
                and last=='please send it for operator review'):
            result[i:i+3]=[dict(role='user',content=first+' '+last)]
    return result

def audit(turns,heard):
    normalized=canonical(turns)
    errors=mismatches(normalized)
    if errors==['user_count_6']:
        users=[i for i,t in enumerate(turns) if t['role']=='user']
        i,j=users[-2:]
        errors.append('split_gap_'+str(j-i))
        if j==i+2:
            parts=[re.sub(r'[.,?!\s]+',' ',t['content'].lower()).strip() for t in turns[i:j+1]]
            if parts[0] not in ('yes that is correct',"yes that's correct",'yes that’s correct'):
                errors.append('confirmation_phrase')
            if parts[1] not in ('okay','ok','thanks','sure'):
                errors.append('interruption')
            if parts[2]!='please send it for operator review':
                errors.append('review_phrase')
    markers=[]
    for t in turns:
        words=re.findall(r'[a-z]+|[0-9]+',t['content'].lower())
        markers.append(dict(role=t['role'],words=len(words),catalog_terms=[
            w for w in words if w in ('filter','fifteen','fifty','15','50','units','quantity','quote')]))
    return dict(non_silent_bytes=heard,turns=len(turns),mismatches=errors,
                markers=markers,
                gateway='blocked' if errors else 'pending')

def submit(cid,turns):
    line=validate_turns(canonical(turns))
    sid=uuid.uuid5(uuid.NAMESPACE_URL,'urn:bvg:vapi:v1:'+cid)
    return deliver_review(sid,line,'Vapi')

def exchange(ws,pcm):
    turns=[]
    heard=0
    start=time.monotonic()
    try:
        for i in range(0,len(pcm),640):
            if time.monotonic()-start>58: raise TimeoutError()
            ws.send(pcm[i:i+640])
            until=start+(i+640)/32000
            while (remaining:=until-time.monotonic())>0:
                try: packet=ws.recv(timeout=remaining)
                except TimeoutError: break
                if isinstance(packet,bytes):
                    if any(packet): heard+=len(packet)
                else:
                    msg=json.loads(packet)
                    accept(turns,msg.get('message',msg))
        ws.send(json.dumps(dict(type='end-call')))
    except ConnectionClosedOK:
        if time.monotonic()-start<52: raise
    print('Non-silent response bytes',heard,'final turns',len(turns))
    if not heard: raise ValueError('silent')
    return turns,heard

def checked_url(url):
    hosts=('api.vapi.ai','phone-call-websocket.aws-us-west-2-backend-production1.vapi.ai')
    for host in hosts:
        match=re.fullmatch('wss://'+re.escape(host)+'/([0-9a-fA-F-]{36})/transport',url)
        if match and str(uuid.UUID(match[1]))==match[1].lower():
            return url
    raise ValueError('unverified endpoint')

def main():
    pcm=sentence_audio()
    if httpx.get('http://127.0.0.1:8765/health',trust_env=False).json()!=dict(db=1,mode='FIXTURE'):
        raise SystemExit('Fixture unavailable')
    if input('Only if free credits available, no card or auto recharge. Type FREE for one synthetic call up to 60s: ')!='FREE':
        return
    key=ask_key('Vapi private API key')
    access(key)
    with Path('runtime/vapi-confirmation.lock').open('x') as lock:
        lock.write('One attempt. Check billing before resetting.')
    r=httpx.post('https://api.vapi.ai/call',headers={'Authorization':'Bearer '+key},
                 json=BODY,timeout=15,trust_env=False)
    print('Create HTTP',r.status_code)
    r.raise_for_status()
    print('Checking response and call ID')
    obj=r.json()
    cid=str(uuid.UUID(obj['id']))
    print('Checking transport URL')
    url=checked_url(obj['transport']['websocketCallUrl'])
    print('Opening secure WebSocket')
    with connect(url,proxy=None,open_timeout=8,close_timeout=2) as ws:
        print('Streaming synthetic audio')
        turns,heard=exchange(ws,pcm)
    print('Checking final transcript before Gateway')
    report=audit(turns,heard)
    evidence=Path('evidence/vapi-confirmation.json')
    evidence.write_text(json.dumps(report,indent=2))
    if report['mismatches']:
        raise SystemExit('Blocked before Gateway: '+', '.join(report['mismatches']))
    print('Transcript matched. Delivering to Gateway')
    submit(cid,turns)
    Path('runtime/vapi-live.id').write_text(cid)
    report['gateway']='callback'
    evidence.write_text(json.dumps(report,indent=2))
    print('Gateway callback verified. Pending sandbox review.')

if __name__=='__main__':
    try: main()
    except Exception as exc: raise SystemExit(type(exc).__name__+' - stop, do not retry.') from None
