"""Scripted synthetic desk and caller. Never verify an unreviewed ASR candidate."""
from check import *
trace=json.loads(Path('evidence/handsfree.json').read_text())['states']
state=api('status/'+trace[-1]['ticket'])
assert all(s['ticket']==state['ticket'] for s in trace)
if state['status']=='audio_hold':
    assert state==trace[-1] and state['phase']=='review'
    for i,s in enumerate(trace):
        clip=api('replay/'+s['media'],role='desk')
        assert len(clip)>44 and clip[:4]==b'RIFF'
    assert state['fields']==dict(sku='V20',quantity=50,unit='each',date=None,catalog=1,intent='RFQ')
    revised=api('turn',evt('quote V20 50 each','edit',state),'desk')
    api('turn',dict(evt('yes','confirm',revised),binding=state['binding']),expected=409)
    state=api('turn',evt('yes','confirm',revised))
assert state['status'] in ['confirmed','verified','approved_fixture']
print(state['ticket'],state['status'])
