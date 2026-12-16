"""Check saved evidence. No hardware, API or database access."""
import json
from pathlib import Path
def read(name):return json.loads(Path('evidence',name+'.json').read_text())
for first,last,key in [('control','final-audio','hash'),('shift-first','shift','sha'),('voices-first','voices','sha'),('novel','cancel','sha')]:
    a,b=read(first),read(last)
    if isinstance(a,dict):a,b=a['rows'],b['rows']
    assert len(a)==len(b) and all(x[key]==y[key] for x,y in zip(a,b))
    print(first,last,len(a),sum(x['correct'] for x in a),sum(x['correct'] for x in b))
for name in ['handsfree','live-regression']:
    r=read(name)
    assert r['summary']==dict(opens=6,played=6,error='')
    assert all(x['status'] in ['clarifying','audio_hold'] for x in r['states'])
    assert r['states'][-1]['phase']=='review'
s=read('handsfree')['states'][-1]
p=read('guided-p02')
assert p['ticket']==s['ticket'] and p['fields']==s['fields']
assert p['parsed_line']=={'part':'V20','qty':50,'unit':'each'}
assert p['status']=='hold' and not p['counts']['orders'] and not p['counts']['outbox']
print('PASS waveform identity and guided call to isolated P02')
