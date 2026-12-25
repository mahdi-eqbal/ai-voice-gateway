import json
from pathlib import Path
from retell_monitor import project, deliver, select_call, AGENT
from copy import deepcopy

def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('unsafe acceptance')

call=dict(call_type='web_call',call_status='ongoing',agent_id=AGENT,
          call_id='fixture_monitor_v1',start_timestamp=20)
for change in [dict(agent_id='other'),dict(call_type='phone_call'),dict(start_timestamp=1)]:
    reject(select_call,[call|change],10)
reject(select_call,[call,call],10)
cid=select_call([call],10)
words=['quote filter','filter fifteen','fifteen each','change quantity to fifty each',
       'So, fifty units of filter fifteen. Is that correct?',
       "Yes, that's correct. Please send it for operator review."]
turns=[dict(id=str(n),time_sec=n,role='agent' if n==4 else 'user',content=w) for n,w in enumerate(words)]
events=[dict(type='transcript_updated',transcripts=[turns[3]]),
        dict(type='transcript_snapshot',transcripts=turns[:3]+[turns[3]|dict(content='change')]+turns[4:]),
        dict(type='call_ended')]
reject(project,events[:-1])
reject(project,events[2:])
for n,txt in [(3,'change quantity to fifteen each'),(4,'15 of filter fifty is that right'),(5,'cancel')]:
    altered=deepcopy(events)
    altered.insert(-1,dict(type='transcript_updated',transcripts=[turns[n]|dict(content=txt)]))
    reject(project,altered)
line=project(events)
a=deliver(cid,line)
assert a==deliver(cid,line) and a['rev']==1 and a['status']=='callback' and a['fields'] is None
report=dict(input='synthetic monitor events',remote_call=False,negative_cases=9,
            gateway='local FIXTURE',replay_revision=1,status='callback',p02_sent=False)
Path('evidence/monitor-review.json').write_text(json.dumps(report,indent=2))
print(report)
