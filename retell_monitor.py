"""Single synthetic dashboard call. Outbound only. No raw event logging."""
import json, re, sys, time
from src.key_prompt import ask_key
from uuid import uuid5, NAMESPACE_URL
from pathlib import Path
import httpx
from websockets.sync.client import connect
from src.retell_review import review_event

AGENT = 'agent_dd7c4b3a37951559023d01a714'
BASE = 'https://api.retellai.com'

def select_call(items, start):
    if not items:
        return None
    if len(items) != 1:
        raise ValueError()
    c = items[0]
    if (c['agent_id'] != AGENT or c['call_type'] != 'web_call'
            or c['call_status'] != 'ongoing' or c['start_timestamp'] < start
            or not re.fullmatch('[a-zA-Z0-9_-]{1,128}', c['call_id'])):
        raise ValueError()
    return c['call_id']

def project(events):
    turns = {}
    snapshot = False
    for event in events:
        kind = event['type']
        if kind == 'call_ended':
            if not snapshot:
                raise ValueError()
            break
        if kind not in ('transcript_updated','transcript_snapshot'):
            raise ValueError()
        for item in event['transcripts']:
            if item['role'] not in ('agent','user'):
                continue
            if kind == 'transcript_snapshot' and item['id'] in turns:
                continue
            turns[item['id']] = item
        snapshot |= kind == 'transcript_snapshot'
        if len(turns)>64:
            raise ValueError()
    else:
        raise ValueError()
    ordered = sorted(turns.values(), key=lambda i:i['time_sec'])
    return validate_turns(ordered)

def mismatches(ordered):
    def norm(s):
        return re.sub('[^a-z0-9]+',' ',s.lower().replace("'",'').replace('’','')).strip()
    spoken = [(t['role'],norm(t['content'])) for t in ordered]
    users = [s for role,s in spoken if role=='user']
    if len(users)!=5:
        return ['user_count_'+str(len(users))]
    expected=[
        ('intent',('quote filter','i need a quote for a filter')),
        ('product',('filter fifteen','filter 15')),
        ('initial_quantity',('fifteen each','15 each')),
        ('correction',('change quantity to fifty each','change quantity to 50 each',
                       'changed quantity to fifty each','changed quantity to 50 each')),
        ('confirmation',('yes thats correct please send it for operator review',
                         'yes that is correct please send it for operator review'))]
    errors=[name for text,(name,choices) in zip(users,expected) if text not in choices]
    last = max(i for i,t in enumerate(spoken) if t[0]=='user')
    if not last or spoken[last-1][0]!='agent' or not re.fullmatch(
            r'(?:okay )?(?:so )?(?:fifty|50) (?:units )?of (?:the )?filter (?:fifteen|15) is that (?:right|correct)',spoken[last-1][1]):
        errors.append('readback')
    return errors

def validate_turns(ordered):
    errors=mismatches(ordered)
    if errors:
        raise ValueError(','.join(errors))
    # Only the frozen test case can match the checks above.
    return dict(name='request_rfq_review',args=dict(sku='F15',quantity=50,unit='each'))

def deliver(call_id, line):
    sid=uuid5(NAMESPACE_URL,f'urn:bvg:retell:v1:{AGENT}:{call_id}')
    return deliver_review(sid,line,'Retell')

def deliver_review(sid,line,provider):
    with httpx.Client(base_url='http://127.0.0.1:8765/',trust_env=False,timeout=4) as local:
        if local.get('health').raise_for_status().json()!=dict(db=1,mode='FIXTURE'):
            raise ValueError()
        local.headers['X-Lab-Key']=Path('runtime/caller.key').read_text().strip()
        draft=review_event(sid,line,lambda sku:local.get('v1/search_product',params={'sku':sku}).raise_for_status().json(),provider)
        state=local.post('v1/turn',json=draft).raise_for_status().json()
        if state['ticket']!=str(sid) or state['status']!='callback':
            raise ValueError()
        return state

def diagnostic(response):
    allowed = ('date','server','content-type','content-length','connection','x-request-id','x-amzn-requestid')
    return {k:response.headers[k] for k in allowed if k in response.headers}

def require_lab():
    with httpx.Client(base_url='http://127.0.0.1:8765/',trust_env=False,timeout=4) as local:
        if local.get('health').raise_for_status().json()!=dict(db=1,mode='FIXTURE'):
            raise ValueError('lab unavailable')
        local.headers['X-Lab-Key']=Path('runtime/caller.key').read_text().strip()
        item=local.get('v1/search_product',params={'sku':'F15'}).raise_for_status().json()
        if item.get('sku')!='F15' or item.get('unit')!='each':
            raise ValueError('catalog mismatch')

def receive_review(ws):
    end=time.monotonic()+75
    def events():
        for _ in range(1500):
            event=json.loads(ws.recv(timeout=max(0,end-time.monotonic())))
            if event.get('type') in ('transcript_snapshot','call_ended'):
                print(event['type'],flush=True)
            yield event
    try:
        return project(events())
    except ValueError as exc:
        if re.fullmatch(r'(?:user_count_[0-9]+|(?:intent|product|initial_quantity|correction|confirmation|readback)(?:,(?:product|initial_quantity|correction|confirmation|readback))*)',str(exc)):
            print('Blocked before Gateway:',str(exc),flush=True)
        raise

def sandbox_transfer(state,line,*,loopback=False):
    import os,subprocess
    if (not __debug__ or state['status']!='callback' or state['rev']!=1 or state['fields'] is not None
            or line!=dict(name='request_rfq_review',args=dict(sku='F15',quantity=50,unit='each'))):
        raise ValueError()
    mode='--retell-loopback-auto' if loopback else '--retell-auto'
    receipt=Path('runtime')/(mode[2:]+'.ticket')
    try:
        with receipt.open('x') as pending:
            pending.write(state['ticket'])
    except FileExistsError:
        if receipt.read_text().strip()!=state['ticket']:
            raise ValueError('Pending receipt belongs to another request')
    root=Path(__file__).resolve().parent
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(root/p) for p in
             ('.','runtime/retell-desktop-deps','runtime/p02-deps','runtime/monitor-deps')))
    print('Transferring existing Gateway receipt to P02',flush=True)
    subprocess.run([sys.executable,'-s',str(root/'tests/p02.py'),str(Path.home()/'AppData/Local/P02Second/app'),
                    '--exercise',mode,'F15','50','each'],cwd=root,env=env,check=True,timeout=45)
    print('P02 sandbox transfer verified',flush=True)

def main():
    auto=sys.argv[1:]==['--sandbox-auto']
    if auto and (not __debug__ or Path('runtime/retell-auto.ticket').exists()):
        raise SystemExit('Check prior sandbox receipt')
    if not auto and sys.argv[1:] not in ([],['--check'],['--access-only']):
        raise SystemExit('Unknown mode')
    if auto or not sys.argv[1:]:
        require_lab()
    query=dict(limit=2,filter_criteria=dict(agent=[dict(agent_id=AGENT)],
               call_status=dict(type='enum',op='in',value=['ongoing'])))
    with httpx.Client(base_url=BASE,timeout=7,trust_env=False) as api:
        def listing():
            return api.post('/v3/list-calls',json=query)
        probe=listing()
        print('Unauthenticated API probe',probe.status_code,probe.headers.get('content-type','').split(';')[0])
        if '--check' in sys.argv:
            return
        if probe.status_code not in (401,403):
            raise SystemExit('API access unresolved. Do not start a call.')
        auth={'Authorization':'Bearer '+ask_key('Retell private API key')}
        api.headers.update(auth)
        response=listing()
        mime=response.headers.get('content-type','').split(';')[0].strip().lower()
        print('API request with key',response.status_code,mime)
        if response.status_code!=200:
            print('Support details (private):',json.dumps(diagnostic(response)))
        if response.status_code==403 and mime=='text/html':
            raise SystemExit('HTML access denial. Key validity unknown. See docs/RETELL_ACCESS.md.')
        if response.status_code!=200 or not isinstance(response.json().get('items'),list):
            raise SystemExit('Access not verified. Do not start a call.')
        if '--access-only' in sys.argv:
            print('Access verified. No call started.')
            return
        if response.json()['items']:
            raise ValueError()
        start=time.time_ns()//1000000
        print('Ready for one synthetic web call within 90 seconds.',flush=True)
        until=time.monotonic()+90
        while time.monotonic()<until:
            time.sleep(3)
            cid=select_call(listing().raise_for_status().json()['items'],start)
            if cid:
                break
        else:
            raise TimeoutError()
        with connect(f'wss://api.retellai.com/v2/monitor-call/{cid}',additional_headers=auth,
                     proxy=None,open_timeout=6,close_timeout=2,max_size=262144) as ws:
            print('Monitor connected.',flush=True)
            line=receive_review(ws)
        state=deliver(cid,line)
        if auto:
            print('Gateway callback',state['ticket'].replace('-','')[:10],flush=True)
            sandbox_transfer(state,line)
            return
        print('Pending desk review only.',state['ticket'].replace('-','')[:10])

if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit('Review unverified. Check desk before retry. '+type(exc).__name__) from None
