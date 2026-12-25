from vapi_synthetic import accept,submit,audio,validate_turns,audit
assert len(audio())==57*32000
events=[]
for i,text in enumerate(['Quote filter','Which filter?', 'Filter fifteen','How many?', 'Fifteen each','Fifteen units?', 'Change quantity to fifty each','Fifty units of filter fifteen. Is that correct?', "Yes, that's correct. Please send it for operator review."]):
    accept(events,dict(type='transcript',transcriptType='final',role='assistant' if i%2 else 'user',transcript=text))
for invalid in [events[:-1],events[:-2]+events[-1:],events[:7]+[dict(role='agent',content='Fifteen units of filter fifty. Is that correct?')]+events[-1:]]:
    try: validate_turns(invalid)
    except ValueError: pass
    else: raise AssertionError()
for i,label in zip([0,2,4,6,7,8],['intent','product','initial_quantity','correction','readback','confirmation']):
    bad=events.copy()
    bad[i]=dict(events[i],content='unknown')
    assert audit(bad,128)['mismatches']==[label]
assert audit(events,128)['mismatches']==[]
print(submit('fixture',events)['status'])
from vapi_synthetic import sentence_audio,canonical
assert len(sentence_audio())==57*32000
full=[t.copy() for t in events]
for i,text in zip([0,2,4,6],['I need a quote for a filter.', 'The product is filter 15.', 'I need fifteen units.', 'Please change the quantity to 50 units.']):
    full[i]['content']=text
assert validate_turns(canonical(full))==validate_turns(events)
for i,text in [(2,'The product is filter fifty.'),(4,'I need fifty units.'),(6,'Please change the quantity to fifteen units.'),(6,'Please change the quantity to 50 units or 15.'),(7,'Fifteen units of filter fifty. Is that correct?'),(8,'No')]:
    bad=full.copy()
    bad[i]=dict(full[i],content=text)
    assert audit(bad,128)['gateway']=='blocked'
print('Sentence fixture and six rejection checks passed')
split=full[:-1]+[dict(role='user',content='Yes, that is correct.'),
                dict(role='agent',content='Okay.'),
                dict(role='user',content='Please send it for operator review.'),
                dict(role='agent',content='Practice complete. Nothing submitted.')]
assert len(split)==12
assert validate_turns(canonical(split))==validate_turns(events)
assert not audit(split,128)['mismatches']
for i,text in [(8,'No, that is incorrect.'),(9,'Fifteen?'),(9,'Cancel'),(10,'Please do not send it for operator review.'),(7,'Fifteen units of filter fifty. Is that correct?')]:
    bad=split.copy()
    bad[i]=dict(split[i],content=text)
    assert audit(bad,128)['gateway']=='blocked'
assert audit(split[:-2],128)['gateway']=='blocked'
assert submit('fixture',split)['status']=='callback'
print('Split confirmation and six rejection checks passed')
