"""Synthetic WebSocket peer, real local FIXTURE Gateway. No vendor traffic."""
import json
from pathlib import Path
from threading import Thread
import httpx
from websockets.sync.server import serve
from websockets.sync.client import connect
from retell_monitor import require_lab, receive_review, deliver

require_lab()
words = ['I need a quote for a filter.', 'Filter 15.', '15 each.', 'Change quantity to 50 each.',
         'Okay, so fifty units of filter fifteen. Is that correct?',
         "Yes, that's correct. Please send it for operator review."]
turns = [dict(id=str(i), time_sec=i, content=text, role='agent' if i==4 else 'user')
         for i,text in enumerate(words)]

def peer(ws):
    rows=turns if ws.request.path=='/ok' else turns[:-1]
    ws.send(json.dumps(dict(type='transcript_snapshot',transcripts=rows[:3])))
    for row in rows[3:]:
        ws.send(json.dumps(dict(type='transcript_updated',transcripts=[row])))
    ws.send(json.dumps(dict(type='call_ended')))

from retell_monitor import mismatches
for prefix in ('Okay, ', 'Okay, so ', 'So, ', ''):
    sample = turns.copy()
    sample[3] = dict(sample[3], content='Changed quantity to 50 each.')
    sample[4] = dict(sample[4], content=prefix+'fifty units of filter fifteen. Is that correct?')
    assert not mismatches(sample)
    for bad in ('fifteen units of filter fifteen', 'fifty units of filter fifty'):
        sample[4] = dict(sample[4], content=prefix+bad+'. Is that correct?')
        assert mismatches(sample)==['readback']

with serve(peer,'127.0.0.1',0) as server:
    worker=Thread(target=server.serve_forever,daemon=True)
    worker.start()
    def read(path):
        with connect(f'ws://127.0.0.1:{server.socket.getsockname()[1]}/{path}',proxy=None) as ws:
            return receive_review(ws)
    try:
        read('missing')
    except ValueError as exc:
        assert str(exc)=='user_count_4'
    else:
        raise AssertionError('missing consent accepted')
    line=read('ok')
    server.shutdown()
    worker.join(3)

state=deliver('fixture_ws_loopback_v1',line)
assert state['rev']==1 and state['status']=='callback' and state['fields'] is None
assert deliver('fixture_ws_loopback_v1',line)==state
with httpx.Client(base_url='http://127.0.0.1:8765/v1/',trust_env=False,
                  headers={'X-Lab-Key':Path('runtime/desk.key').read_text().strip()}) as desk:
    assert state in desk.get('queue').raise_for_status().json()
    history=desk.get('history/'+state['ticket']).raise_for_status().json()
    assert len(history)==1 and history[0]['action']=='human'
    assert history[0]['source']=='Unconfirmed Retell readback: F15 x 50 each'
print('PASS local WS, missing consent rejected, one callback, desk history',state['ticket'].replace('-','')[:10])

if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--p02']:
        from retell_monitor import sandbox_transfer
        replay=deliver('fixture_auto_transfer_v2',line)
        sandbox_transfer(replay,line,loopback=True)
