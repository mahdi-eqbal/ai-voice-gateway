"""Local synthetic review lifecycle over the running FIXTURE Gateway only."""
import json,uuid,urllib.request,urllib.error,concurrent.futures
from pathlib import Path
BASE='http://127.0.0.1:8765/v1'
keys={r:Path(f'runtime/{r}.key').read_text(encoding='ascii').strip() for r in ('caller','desk','verifier')}
def request(path,role=None,body=None,expected=200):
    headers={'Host':'127.0.0.1:8765'}
    if role:headers['X-Lab-Key']=keys[role]
    data=json.dumps(body).encode() if body is not None else None
    if data is not None:headers['Content-Type']='application/json'
    req=urllib.request.Request(BASE+path,data=data,headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=5) as response:
            assert response.status==expected
            return json.load(response) if 'json' in response.headers.get('Content-Type','') else None
    except urllib.error.HTTPError as error:
        assert error.code==expected,(path,error.code,expected)
        return None
def event(ticket,previous,action,text,binding='',event=None):
    return {'event':event or str(uuid.uuid4()),'ticket':str(ticket),'previous':previous,'action':action,'text':text,'binding':binding}
with urllib.request.urlopen('http://127.0.0.1:8765/health',timeout=4) as response:
    health=json.load(response)
assert health=={'db':1,'mode':'FIXTURE'},health
ticket=uuid.uuid4()
draft=event(ticket,0,'draft','quote V20 2 each')
s=request('/turn','caller',draft)
assert s['status']=='validated' and (s['fields']['sku'],s['fields']['quantity'])==('V20',2)
# Same event and body are idempotent. Reusing the event with altered content is rejected.
assert request('/turn','caller',draft)==s
bad=dict(draft,text='quote V20 3 each')
request('/turn','caller',bad,409)
# Wrong role and stale revision cannot advance the request.
request('/turn','desk',event(ticket,s['rev'],'confirm','yes',s['binding']),403)
confirmed=request('/turn','caller',event(ticket,s['rev'],'confirm','yes',s['binding']))
request('/turn','caller',event(ticket,s['rev'],'confirm','yes',s['binding']),409)
verified=request('/turn','verifier',event(ticket,confirmed['rev'],'verify','fixture contact checked',confirmed['binding']))
approved_event=event(ticket,verified['rev'],'approve','review only',verified['binding'])
with concurrent.futures.ThreadPoolExecutor(8) as pool:
    results=list(pool.map(lambda _:request('/turn','desk',approved_event),range(8)))
approved=results[0]
assert approved['status']=='approved_fixture' and all(result==approved for result in results)
assert request('/turn','desk',approved_event)==approved
request('/turn','desk',event(ticket,approved['rev'],'approve','review only',approved['binding']),409)
queue=request('/queue','desk')
visible=next(row for row in queue if row['ticket']==str(ticket))
assert visible==approved and visible['receipt']=='FIXTURE-'+str(ticket)
history=request('/history/'+str(ticket),'desk')
assert [row['action'] for row in history]==['draft','confirm','verify','approve']
request('/queue',None,expected=403)
print('PASS FIXTURE lifecycle, roles, stale revisions, idempotency, queue, and history')

