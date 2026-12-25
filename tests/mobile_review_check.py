from src.mobile_review import candidate,append_final
from mobile_vapi import review
from unittest.mock import Mock,patch
from uuid import uuid4
import json
def play(*items):
    turns=[]
    for item in items:
        append_final(turns,'assistant' if item.startswith('>') else 'user',item.lstrip('>'))
    return candidate(turns)
first='I need fifteen units of filter fifteen.'
back='>You want 15 units of filter 15. Is that correct?'
final='>You want 50 units of filter 15. Is that correct?'
start=[first,back,'Actually,','make it 50 units.']
line=play(*start,final,'Yes, that’s correct.')
assert line==dict(sku='F15',quantity=50,unit='each')
assert play(first,back,'Change the model to filter fifty','>You want 15 units of filter 50.','>Is that correct?','Yes')['sku']=='F50'
assert play('Valve twenty','>How many?','Two units','>You want 2 units of valve 20. Is that correct?','Correct')['quantity']==2
for items in [start+[back,'Yes'],start+[final,'No'],start+[final,'Yes','>OK','Cancel'],start+[final,'Yes','>OK','Change quantity to 2'],[first,back,'Change one to fifty',back,'Yes'],[first,back,'Yes and no'],[first,back,'Yes','>Done','Make it 2 units','>OK','Yes'],['I need 15.5 units of filter fifteen',back,'Yes']]:
    assert play(*items) is None
with patch('mobile_vapi.deliver_review') as deliver, patch('mobile_vapi.save_receipt'):
    phone=Mock()
    phone.recv.return_value='review:forged'
    review(phone,uuid4(),line)
    deliver.assert_not_called()
    phone.recv.side_effect=lambda **kw:'review:'+json.loads(phone.send.call_args.args[0])['nonce']
    review(phone,uuid4(),line)
    deliver.assert_called_once()
    phone.send.assert_called_with('queued:'+deliver.call_args.args[0].hex[:10])
print('PASS corrections, ambiguous changes, cancellation, stale yes and one-time review')
from mobile_vapi import relay
def run_end(response):
    remote,phone=Mock(),Mock()
    def stream():
        for role,text in [('user',first),('assistant',back[1:]),('user','Yes')]:
            yield json.dumps(dict(type='transcript',role=role,transcriptType='final',transcript=text))
    remote.__iter__=lambda self:stream()
    def incoming(**kw):
        last=phone.send.call_args.args[0] if phone.send.called else ''
        if last=='auto-preview':return response
        if 'nonce' in last:return 'review:'+json.loads(last)['nonce']
        raise TimeoutError
    phone.recv.side_effect=incoming
    with patch('mobile_vapi.deliver_review') as deliver, patch('mobile_vapi.save_receipt'):
        result=relay(phone,remote,session=uuid4())
        assert deliver.call_count==int(response=='ready-preview'),result
run_end('ready-preview')
run_end('stop')
print('PASS automatic preview, explicit review and cancel')
more='>Practice complete. Nothing submitted. Anything else to practice?'
previous=[first,back,'Yes. Correct.',more]
assert play(*previous,'No. Thanks.','>Thank you. Have a good day.')==dict(sku='F15',quantity=15,unit='each')
for response in ['Cancel','No','No thanks cancel','No thanks change it to fifty','Stop']:
    assert play(*previous,response) is None
assert play(first,back,'No thanks') is None
assert play(first,back,'Yes',final,'No thanks') is None
assert play(first,back,'Yes','>Anything else to practice?','No thanks','>Bye','Cancel') is None
print('PASS 15 preserved after polite decline, 8 unsafe cases rejected')
