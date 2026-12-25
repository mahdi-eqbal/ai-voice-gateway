"""Dedicated synthetic voice diagnostic, no live phone or gateway."""
import time,json,uuid,httpx
from pathlib import Path
from vapi_sim_lab import settings,ask_key,base,state

folder=Path('runtime/voice-check')
def config(extra=''):
    a=settings()['assistant']
    a['name']='BVG synthetic transcript only'
    a['artifactPlan']['transcriptPlan']['enabled']=True
    a['model']['messages'][0]['content']+=extra
    assert a['artifactPlan']['recordingEnabled'] is False
    assert not a['artifactPlan']['loggingEnabled'] and not a['serverMessages']
    assert not a.get('server') and not a['model'].get('tools')
    return a

def run(api):
    folder.mkdir(exist_ok=True)
    st=json.loads(state.read_text())
    suite=str(uuid.UUID(st['websocketSuite']))
    def request(method,path,**kw):
        r=api.request(method,path,**kw)
        print(method,path[:30],r.status_code,flush=True)
        if r.is_error:
            (folder/'error.txt').write_text(str(r.status_code)+' '+(str(r.json().get('message'))[:350] if r.status_code==400 else ''))
            raise SystemExit('Stopped')
        return r.json()
    def save(name,data):
        (folder/name).write_text(json.dumps(data,indent=2),encoding='utf8')
    for stage in ['baseline','retest']:
        if (folder/(stage+'.json')).exists():continue
        extra=''
        if stage=='retest':
            for _ in range(600):
                if (folder/'stop').exists():return
                if (folder/'retest.txt').exists():break
                time.sleep(1)
            else:return
            extra='\n'+(folder/'retest.txt').read_text(encoding='utf8')
        a=request('POST','/assistant',json=config(extra))
        art=a['artifactPlan']
        if art.get('recordingEnabled') is not False or not art.get('transcriptPlan',{}).get('enabled'):
            raise SystemExit('Unexpected artifact config')
        aid=a['id']
        payload=dict(simulations=[dict(type='simulationSuite',simulationSuiteId=suite)],target=dict(type='assistant',assistantId=aid),transport=dict(provider='vapi.websocket'),iterations=1)
        result=request('POST',base+'/run',json=payload,headers={'Idempotency-Key':'bvg-voice-'+suite+'-'+stage})
        rid=result['id']
        for _ in range(52):
            result=request('GET',base+'/run/'+rid)
            data={k:result.get(k) for k in ('id','status','itemCounts','cost')}
            data['keys']=list(result)
            data['assistant']=aid
            save(stage+'.json',data)
            if result.get('status')=='ended':break
            time.sleep(4)
        else:return
        calls=request('GET','/call',params={'assistantId':aid,'limit':3})
        if isinstance(calls,list):
            save(stage+'-text.json',[dict(cost=c.get('cost'),reason=c.get('endedReason'),text=c.get('transcript') or (c.get('artifact') or {}).get('transcript')) for c in calls if c.get('assistantId')==aid])
        print(data['itemCounts'])
if __name__=='__main__':
    with httpx.Client(base_url='https://api.vapi.ai',trust_env=False,timeout=25,headers={'Authorization':'Bearer '+ask_key('Vapi Private Key - synthetic voice only - up to two 60s tests')}) as api:
        run(api)
