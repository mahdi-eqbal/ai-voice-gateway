"""Manual projection of observed synthetic call 3. No live webhook."""
import uuid,json
from pathlib import Path
from check import api,evt
from src.retell_review import review_event, Candidate
from src.handoff import submit

def lookup(sku):
    return api('search_product?sku='+sku)

line=dict(sku='F15',quantity=50,unit='each')
def envelope(args):
    return dict(name='request_rfq_review',args=args)

if __name__=='__main__':
    session=uuid.uuid5(uuid.NAMESPACE_URL,'urn:bvg:retell:lab:call-3:readback')
    for bad in [dict(line,quantity=True),dict(line,quantity=100),dict(line,quantity='50'),
                dict(line,sku='F51'),dict(line,confirmed=True),dict(line,role='desk'),
                dict(line,unit='box'),dict(line,lines=[line]),{}]:
        try:
            review_event(session,envelope(bad),lambda _:1/0)
        except ValueError:
            continue
        raise AssertionError('unsafe payload accepted')
    event=review_event(session,envelope(line),lookup)
    held=api('turn',event)
    assert held==api('turn',event)==api('status/'+str(session))
    assert held['status']=='callback' and held['owner']=='desk' and held['fields'] is None
    assert held in api('queue',role='desk')
    api('turn',review_event(session,envelope(dict(line,quantity=15)),lookup),expected=409)
    api('turn',evt('yes','confirm',held),expected=409)
    api('turn',evt('review only','approve',held),'desk',expected=409)
    try:
        submit(held,lambda _:1/0)
    except ValueError:
        pass
    else:
        raise AssertionError('P02 must reject unconfirmed candidate')
    report=dict(mode='Manual projection of hosted readback into LOCAL_LIVE Gateway',
                fixture_schema=True,webhook=False,desk_visible=True,unconfirmed=True,
                replay='same ticket',invalid_rejected=9,conflicting_replay_http=409,
                direct_confirmation_http=409,p02_sent=False,readback=line)
    Path('evidence/retell-review.json').write_text(json.dumps(report,indent=2))
    print(report)

