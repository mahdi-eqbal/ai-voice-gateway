"""Local UDP dialog smoke lab. Synthetic peers only. No registration or PSTN."""
import lab,socket,struct,time,audioop,io,wave,secrets,json,uuid
from pathlib import Path
from check import api,evt
def endpoint():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    s.bind(('127.0.0.1',0))
    s.settimeout(2)
    return s
a,b,tx,rx=[endpoint() for _ in range(4)]
def addr(s):return '127.0.0.1:'+str(s.getsockname()[1])
def send(s,d,payload):
    s.sendto(payload,d.getsockname())
    msg,origin=d.recvfrom(4096)
    assert origin==s.getsockname()
    return msg
def sdp(s):
    return f'v=0\r\no=lab 1 1 IN IP4 127.0.0.1\r\ns=Lab\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\nm=audio {s.getsockname()[1]} RTP/AVP 0\r\na=rtpmap:0 PCMU/8000\r\n'
cid=uuid.uuid4().hex+'@localhost'
trace=[]
def exchange(method,code='200 OK'):
    seq=2 if method=='BYE' else 1
    common=f'Via: SIP/2.0/UDP {addr(a)};branch=z9hG4bK{secrets.token_hex(6)}\r\nFrom: <sip:lab@{addr(a)}>;tag=src\r\nTo: <sip:desk@{addr(b)}>'
    tail=f'\r\nCall-ID: {cid}\r\nCSeq: {seq} {method}\r\n'
    def body(s):
        text=sdp(s) if method=='INVITE' and code=='200 OK' else ''
        return ('Content-Type: application/sdp\r\n' if text else '')+f'Content-Length: {len(text)}\r\n\r\n'+text
    req=f'{method} sip:desk@{addr(b)} SIP/2.0\r\n'+common+('' if method=='INVITE' else ';tag=dst')+tail+f'Max-Forwards: 1\r\nContact: <sip:lab@{addr(a)}>\r\n'+body(tx)
    got=send(a,b,req.encode()).decode()
    assert got.startswith(method+' ') and cid in got
    trace.append(method)
    if method=='ACK':return
    res='SIP/2.0 '+code+'\r\n'+common+';tag=dst'+tail+f'Contact: <sip:desk@{addr(b)}>\r\n'+body(rx)
    received=send(b,a,res.encode()).decode()
    assert received.startswith('SIP/2.0 '+code)
    if method=='INVITE':assert 'm=audio '+str(rx.getsockname()[1]) in received
    trace.append(code)
exchange('INVITE')
exchange('ACK')
with wave.open('runtime/clip0.wav') as w:pcm=w.readframes(w.getnframes())
wire=audioop.lin2ulaw(audioop.ratecv(pcm,2,1,16000,8000,None)[0],2)
out=bytearray()
start=time.perf_counter()
for i,off in enumerate(range(0,len(wire),160)):
    time.sleep(max(0,start+.02*i-time.perf_counter()))
    pkt=struct.pack('!BBHII',128,128 if not i else 0,i,160*i,1234)+wire[off:off+160].ljust(160,b'\xff')
    msg=send(tx,rx,pkt)
    assert struct.unpack('!H',msg[2:4])[0]==i
    out.extend(msg[12:])
exchange('BYE')
buf=io.BytesIO()
with wave.open(buf,'wb') as w:
    w.setparams((1,2,16000,0,'NONE','NONE'))
    w.writeframes(audioop.ratecv(audioop.ulaw2lin(bytes(out),2),2,1,8000,16000,None)[0])
data=api('audio',buf.getvalue())
s=api('turn',evt(media=data['media']))
assert s['status'] in ['audio_hold','callback']
print(json.dumps(dict(mode='FIXTURE loopback UDP',trace=trace,packets=i+1,codec='PCMU',fields=s['fields'],heard=data['heard'],ticket=s['ticket'],status=s['status'])))

