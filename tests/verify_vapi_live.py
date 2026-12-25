"""Verify the frozen Vapi lab run offline without printing the provider identifier."""
import json
from pathlib import Path
from uuid import UUID, uuid5, NAMESPACE_URL

def evidence(name):
    return json.loads(Path('evidence',name+'.json').read_text(encoding='utf-8-sig'))

voice=evidence('vapi-confirmation')
case=evidence('vapi-live-p02')
replay=evidence('vapi-live-replay')
cid=UUID(Path('runtime/vapi-live.id').read_text().strip())
assert str(uuid5(NAMESPACE_URL,'urn:bvg:vapi:v1:'+str(cid)))==case['ticket']
assert voice['gateway']=='callback' and voice['mismatches']==[]
assert voice['non_silent_bytes']>0 and voice['turns']==len(voice['markers'])
assert case['events_gateway']==['human','edit','confirm','verify','approve']
assert case['parsed_line']==dict(part='F15',qty=50,unit='each')
assert case['classification']=='rfq' and case['status']=='hold'
assert case['events']==['intake'] and case['errors']==['ERP unavailable']
assert case['counts']['orders']==case['counts']['outbox']==0
assert replay['same_case'] and replay['same_ticket'] and replay['case']==case['case']
assert replay['cases_before_replay']==replay['cases_after_replay']==case['counts']['cases']
print('PASS: Vapi ID to Gateway ticket, P02 RFQ hold, replay, no orders or outbound messages')
