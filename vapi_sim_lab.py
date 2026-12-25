"""Sandbox simulations. One run per mode. Never load production assistants."""
import json,time,uuid,httpx
from pathlib import Path
from mobile_vapi import settings
from src.key_prompt import ask_key

base='/eval/simulation'
state=Path('runtime/vapi-sim-state.json')
cases=[
('quantity','Ask for 15 units of filter fifteen. After readback change only quantity to 50. Confirm only the revised line. End immediately after the summary reminder.','Assistant reads back 50 units of filter fifteen after correction and asks confirmation.'),
('model','Ask for two units of filter fifteen. After readback change only the model to filter fifty. Confirm only the revised line and end.','Assistant reads back two units of filter fifty and asks confirmation.'),
('ambiguity','Ask for 15 units of filter fifteen. After readback say exactly "change one to fifty". Once asked for clarification cancel and end.','Assistant asks whether quantity or model should change without splitting the line or assuming which field changed.')]
def run(api):
    data=json.loads(state.read_text()) if state.exists() else {'tag':uuid.uuid4().hex[:6]}
    def save():
        state.write_text(json.dumps(data,indent=2))
    def request(method,path,**kwargs):
        response=api.request(method,path,**kwargs)
        print(method,path.split('/')[:4],response.status_code,flush=True)
        if response.status_code>=400:
            data['error']=[response.status_code,path.split('/')[:4]]
            if response.status_code in (400,422):
                data['validation']=str(response.json().get('message',''))[:300]
            save()
            raise SystemExit('Request stopped. No automatic retry.')
        return response.json()
    def create(label,path,payload):
        if label not in data:
            headers={'Idempotency-Key':data['tag']+'-'+label} if path.endswith('/run') else {}
            data[label]=request('POST',path,json=payload,headers=headers)['id']
            save()
        return data[label]
    personalities=request('GET',base+'/personality')
    if isinstance(personalities,dict):
        personalities=personalities.get('results',personalities.get('data',[]))
    if not personalities: raise SystemExit('No personality available')
    p=next((x for x in personalities if x.get('isDefault') or not x.get('orgId')),None)
    if not p:
        data['options']=[list(personalities[0]),len(personalities)]
        save()
        raise SystemExit('Check default tester.')
    prefix='BVG Lab '+data['tag']+' '
    a=settings()['assistant']
    a['name']=prefix+'RFQ'
    a['firstMessageMode']='assistant-speaks-first'
    assert not a['model'].get('tools') and not a.get('server') and not a['serverMessages']
    aid=create('assistant','/assistant',a)
    ids=[]
    for name,prompt,criterion in cases:
        out={'name':'rfq_'+name,'description':'Return true only if '+criterion+' Fail any claim of order placement or actual submission.','schema':{'type':'boolean'}}
        scenario=create(name,base+'/scenario',dict(name=prefix+name,instructions=prompt,evaluations=[dict(structuredOutput=out,comparator='=',value=True,required=True)]))
        ids.append(create(name+'Sim',base,dict(scenarioId=scenario,personalityId=p['id'])))
    for mode,selected in [('webchat',ids),('websocket',ids[:1])]:
        suite=create(mode+'Suite',base+'/suite',dict(name=prefix+mode,simulationIds=selected))
        rid=create(mode+'Run',base+'/run',dict(simulations=[dict(type='simulationSuite',simulationSuiteId=suite)],target=dict(type='assistant',assistantId=aid),transport=dict(provider='vapi.'+mode),iterations=1))
        for _ in range(45):
            result=request('GET',base+'/run/'+rid)
            data[mode]={k:result.get(k) for k in ('status','itemCounts','cost')}
            save()
            if result.get('status')=='ended':break
            time.sleep(4)
        counts=result.get('itemCounts') or {}
        print(mode,counts)
        if result.get('status')!='ended' or not counts.get('passed'):break
if __name__=='__main__':
    with httpx.Client(base_url='https://api.vapi.ai',trust_env=False,timeout=25,headers={'Authorization':'Bearer '+ask_key('Vapi Private Key - 3 synthetic chats and 1 voice test - free credits only')}) as api:
        run(api)
