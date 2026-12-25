import threading,json
from mobile_vapi import settings,relay,BODY
from websockets.sync.client import connect
from websockets.sync.server import serve
config=settings()
assert 'keyterm' not in BODY['assistant']['transcriber']
assert config['assistant']['maxDurationSeconds']==60
assert not config['assistant']['artifactPlan']['recordingEnabled']
assert not config['assistant']['artifactPlan']['transcriptPlan']['enabled']
assert 'tools' not in config['assistant']['model']
frame=b'\x01\x00'*320
finished=threading.Event()
def provider(ws):
    assert ws.recv(timeout=3)==frame
    ws.send(frame)
    ws.send(json.dumps(dict(type='transcript',role='user',transcriptType='final',transcript='Filter fifty')))
    ws.send('{"type":"user-interrupted"}')
    assert ws.recv(timeout=3)=='{"type":"end-call"}'
    finished.set()
def run(s):
    threading.Thread(target=s.serve_forever,daemon=True).start()
    return 'ws://127.0.0.1:'+str(s.socket.getsockname()[1])
with serve(provider,'127.0.0.1',0) as vendor:
    url=run(vendor)
    def bridge(ws):
        with connect(url,proxy=None) as remote: relay(ws,remote,3)
    with serve(bridge,'127.0.0.1',0) as gateway:
        with connect(run(gateway),proxy=None) as phone:
            phone.send(frame)
            assert phone.recv(timeout=3)==frame
            assert json.loads(phone.recv(timeout=3))==dict(role='user',text='Filter fifty')
            assert phone.recv(timeout=3)=='interrupt'
            phone.send('stop')
            assert finished.wait(3)
        gateway.shutdown()
    vendor.shutdown()
print('PASS local duplex, transcript, interruption, hangup and isolated config')
from websockets.exceptions import ConnectionClosedError,ConnectionClosedOK
from unittest.mock import Mock
for exc in (ConnectionClosedOK, ConnectionClosedError):
    for side in ('phone','remote'):
        p,r=Mock(),Mock()
        wait=threading.Event()
        r.close.side_effect=wait.set
        def packets():
            if side=='remote': raise exc(None,None)
            wait.wait(1)
            yield from ()
        r.__iter__=lambda self:packets()
        p.recv.side_effect=exc(None,None) if side=='phone' else TimeoutError()
        try:
            assert relay(p,r,1)=='Audio session ended. No submission.'
            assert exc is ConnectionClosedOK
        except ConnectionClosedError:
            assert exc is ConnectionClosedError
        r.close.assert_called_once()
print('PASS normal and abnormal closure in both directions')

from contextlib import redirect_stdout
from io import StringIO
for reason in ('stop','hidden','timeout','slow','limit'):
    p,r=Mock(),Mock()
    wait=threading.Event()
    def hold():
        wait.wait(1)
        yield from ()
    r.__iter__=lambda self: hold()
    r.close.side_effect=wait.set
    p.recv.return_value=reason
    output=StringIO()
    with redirect_stdout(output):
        relay(p,r,0 if reason=='limit' else 1)
    assert 'Local end signal '+reason in output.getvalue()
    if reason=='limit': p.send.assert_called_once_with('limit')
print('PASS 5 end signals')
