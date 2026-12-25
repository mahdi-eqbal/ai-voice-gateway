"""Synthetic speech plus transactional operator handoff. No external traffic."""
import json
from pathlib import Path
from uuid import uuid4
import gateway as g
from src.voice import decode,speak
from src.dialogue import project

rejected=[]
for dialog,phrases in [
    (True,['filter sixteen','filter sixty','pump twenty','change product to pump twenty']),
    (False,['quote pump fifteen two each','quote filter ten two each',
            'quote filter sixteen two each','quote filter sixty two each'])]:
    for phrase in phrases:
        result=decode(speak(phrase),dialog)
        assert not result['text'] and not result['heard'],(phrase,result['heard'])
        assert result['decision']=='operator',(phrase,result['decision'])
        rejected.append(dict(result,dialog=dialog))

for phrase in ['quote filter fifteen two each','quote valve twenty one each']:
    assert g.parse(decode(speak(phrase))['text']),phrase
state={}
for phrase,expected in json.loads(Path('fixtures/dialog.json').read_text()):
    result=decode(speak(phrase),True)
    line=g.parse(project(state,result['heard'],result['reason']))
    actual=state['phase'] if state['phase']!='readback' else f"{line['sku']} {line['quantity']}"
    assert actual==expected,(phrase,actual)

with g.lab.connect() as db,db.transaction(force_rollback=True):
    def apply(s,action='draft',role='caller',audio=None,text=''):
        mid=None
        if audio:
            mid=uuid4()
            db.execute("insert into media_v1 values(%s,'caller',%s,null,%s,now())",
                       (mid,g.digest(mid.bytes),g.Jsonb(audio)))
        t=g.Turn(ticket=s['ticket'],event=uuid4(),previous=s['rev'],action=action,
                 media=mid,text=text,binding=s.get('binding',''))
        return g.apply_turn(t,role,db)
    for item in (rejected[3],rejected[-1]):
        initial=apply(dict(ticket=uuid4(),rev=0),audio=dict(dialog=True,heard='quote filter fifteen two each'))
        held=apply(initial,audio=item)
        assert held['status']=='callback' and held['owner']=='desk'
        assert not held['fields'] and not held.get('slots') and held['review_reason']=='catalog_unverified'
        for kwargs in [dict(audio=dict(dialog=True,heard='yes')),dict(action='confirm',text='yes'),
                       dict(text='quote F15 2 each')]:
            try:apply(held,**kwargs)
            except g.HTTPException as e:assert e.status_code==409
            else:raise AssertionError('unsafe resume')
        if item['dialog']:
            assert apply(held,audio=dict(dialog=True,heard='cancel'))['status']=='cancelled'
        else:
            ack=apply(held,'ack','desk')
            try:apply(ack,'edit','desk',text='quote V21 2 each')
            except g.HTTPException as e:assert e.status_code==422
            else:raise AssertionError('unknown SKU cleared hold')
            corrected=apply(ack,'edit','desk',text='quote V20 2 each')
            assert corrected['status']=='validated' and 'review_reason' not in corrected
            assert corrected['binding']!=initial['binding']
            cancelled=apply(corrected,'cancel')
            assert cancelled['status']=='cancelled' and not cancelled['fields']
            try:apply(cancelled,'edit','desk',text='quote F15 2 each')
            except g.HTTPException as e:assert e.status_code==409
            else:raise AssertionError('cancelled request reopened')
print('PASS 8 rejected, 2 valid, 7 dialogue turns, stale assent blocked, cancellation and desk recovery')
