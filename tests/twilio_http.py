"""Signed HTTP rehearsal on loopback. Never uses Twilio credentials or telephone service."""
import secrets, socket, sys, threading, time, uuid
from pathlib import Path
from xml.etree import ElementTree as ET
sys.path[:0]=[str(Path(p).resolve()) for p in ('.','runtime/twilio-deps','runtime/retell-desktop-deps','runtime/p02-deps','runtime/monitor-deps')]
import httpx, uvicorn
from twilio_trial import make_app, deliver, RequestValidator
if not __debug__: raise SystemExit('Enable assertions')
token=secrets.token_hex(16)
sign=RequestValidator(token)
origin='https://example.invalid'
path='/voice/'+secrets.token_hex(16)
form=dict(From='+12025550101',To='+12025550102',Direction='outbound-api',CallSid='CA'+secrets.token_hex(16))
completed=[]
def send():
    deliver(uuid.uuid5(uuid.NAMESPACE_URL,'fenmere:twilio:local:v1'),'twilio-local')
    completed.append(True)
app=make_app(origin,path,token,form['To'],form['From'],send,outbound=True)
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    server=uvicorn.Server(uvicorn.Config(app,access_log=False,log_level='error'))
    thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
    thread.start()
    try:
        for i in range(100):
            if server.started: break
            time.sleep(.03)
        with httpx.Client(base_url='http://127.0.0.1:'+str(sock.getsockname()[1]),trust_env=False) as client:
            wrong=dict(form,Direction='inbound')
            assert client.post(path+'/0',data=wrong,headers={'X-Twilio-Signature':sign.compute_signature(origin+path+'/0',wrong)}).status_code==403
            for n,words in enumerate(['','Filter fifteen.','Fifteen each.','Change quantity to fifty each.','Yes, please send it for operator review.']):
                if n: form['SpeechResult']=words
                url=path+'/'+str(n)
                headers={'X-Twilio-Signature':sign.compute_signature(origin+url,form)}
                reply=client.post(url,data=form,headers=headers).raise_for_status()
                xml=ET.fromstring(reply.content)
                if n<4:
                    assert xml.find('Gather').get('action')==origin+path+'/'+str(n+1)
                else:
                    assert 'Practice ended' in xml.findtext('Say')
                    assert client.post(url,data=form,headers=headers).content==reply.content
    finally:
        server.should_exit=True
        thread.join(55)
    assert completed==[True] and not thread.is_alive()
    print('PASS 5 signed HTTP steps + duplicate final, one sandbox delivery')
