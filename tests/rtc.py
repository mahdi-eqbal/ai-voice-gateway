"""Private, synthetic two-peer WebRTC exercise. No external signaling."""
import asyncio, io, json, time, wave, fractions
from pathlib import Path
from unittest.mock import patch
import sys
if __name__ == '__main__' and sys.argv[1:] == ['--isolated']:
    if not (sys.flags.isolated and sys.flags.no_site):
        raise SystemExit('Use python -I -S -B tests/rtc.py --isolated from outputs')
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runtime/rtc-isolated/lib'))
import aioice.ice, av, webrtcvad
from aiortc import AudioStreamTrack, RTCConfiguration, RTCPeerConnection

def pcm(raw):
    with wave.open(io.BytesIO(raw)) as w:
        assert w.getparams()[:3] == (1, 2, 16000)
        return w.readframes(w.getnframes())

def wav(data):
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setparams((1,2,16000,0,'NONE','NONE'))
        w.writeframes(data)
    return out.getvalue()

class Line(AudioStreamTrack):
    def __init__(self):
        super().__init__()
        self.pending = bytearray()
        self.tick = 0
        self.interruptions = 0

    async def recv(self):
        if not self.tick:
            self.start = time.monotonic()
        await asyncio.sleep(max(0, self.start + self.tick/16000 - time.monotonic()))
        frame = av.AudioFrame(format='s16', layout='mono', samples=320)
        frame.planes[0].update(bytes(self.pending[:640]).ljust(640,b'\0'))
        del self.pending[:640]
        frame.pts = self.tick
        frame.sample_rate = 16000
        frame.time_base = fractions.Fraction(1,16000)
        self.tick += 320
        return frame

async def segments(track, queue, outgoing):
    vad = webrtcvad.Vad(2)
    resampler = av.AudioResampler(format='s16', layout='mono', rate=16000, frame_size=320)
    data = bytearray()
    voiced = quiet = 0
    while True:
        for frame in resampler.resample(await track.recv()):
            chunk = bytes(frame.planes[0])[:640]
            data.extend(chunk)
            if vad.is_speech(chunk,16000):
                voiced += 1
                quiet = 0
                if voiced == 4 and outgoing is not None and outgoing.pending:
                    outgoing.interruptions += 1
                    outgoing.pending.clear()
            else:
                quiet += 1
            if quiet >= 20 or len(data) >= 256000:
                if voiced >= 4:
                    await queue.put(wav(data))
                voiced = quiet = 0
                data = data[-6400:]

async def run(isolated=False):
    left, right = [RTCPeerConnection(RTCConfiguration(iceServers=[])) for _ in range(2)]
    caller, agent = Line(), Line()
    left.addTrack(caller)
    right.addTrack(agent)
    tasks = []
    inbound, replies = asyncio.Queue(), asyncio.Queue()
    left.on('track', lambda t: tasks.append(asyncio.create_task(segments(t,replies,None))))
    right.on('track', lambda t: tasks.append(asyncio.create_task(segments(t,inbound,agent))))
    log = []
    try:
        for a,b,offer in [(left,right,True),(right,left,False)]:
            await a.setLocalDescription(await (a.createOffer() if offer else a.createAnswer()))
            hosts = [s.split()[4] for s in a.localDescription.sdp.splitlines() if s.startswith('a=candidate:')]
            assert set(hosts) == {'127.0.0.1'}
            await b.setRemoteDescription(a.localDescription)
        for _ in range(100):
            if left.connectionState == right.connectionState == 'connected':
                break
            await asyncio.sleep(.05)
        assert left.connectionState == right.connectionState == 'connected'
        await asyncio.sleep(.5)
        assert inbound.empty() and replies.empty()
        if isolated:
            sample=pcm(Path('runtime/dialog0.wav').read_bytes())
            caller.pending.extend(sample)
            first=await asyncio.wait_for(inbound.get(),8)
            assert len(pcm(first))>3200
            agent.pending.extend(sample)
            response=await asyncio.wait_for(replies.get(),8)
            assert len(pcm(response))>3200
            agent.pending.extend(sample*3)
            await asyncio.sleep(.4)
            caller.pending.extend(sample)
            await asyncio.wait_for(inbound.get(),8)
            assert agent.interruptions==1 and not agent.pending
            print('PASS loopback only, two-way synthetic audio, VAD and interruption')
            return
        from check import api, evt
        state = None
        for i,(_,expected) in enumerate(json.loads(Path('fixtures/dialog.json').read_text())[:4]):
            if i == 3:
                # Speak during a long repeat of the previous readback.
                agent.pending.extend(pcm(reply)*2)
                await asyncio.sleep(.5)
            caller.pending.extend(pcm(Path(f'runtime/dialog{i}.wav').read_bytes()))
            audio = await asyncio.wait_for(inbound.get(), 10)
            start = time.monotonic()
            result = await asyncio.to_thread(api,'audio?dialog=true',audio)
            state = await asyncio.to_thread(api,'turn',evt(state=state,media=result['media']))
            if i == 3:
                assert agent.interruptions == 1 and not agent.pending
                await asyncio.sleep(.8)
                while not replies.empty():
                    replies.get_nowait()
            reply = await asyncio.to_thread(api,f"reply/{state['ticket']}?rev={state['rev']}")
            agent.pending.extend(pcm(reply))
            ms = round(1000*(time.monotonic()-start))
            received = await asyncio.wait_for(replies.get(),15)
            actual = state['phase']
            if actual == 'readback':
                actual = f"{state['fields']['sku']} {state['fields']['quantity']}"
            log.append(dict(expected=expected, actual=actual, heard=result['heard'], vad_end_to_queue_ms=ms,
                            return_segment_ms=len(pcm(received))//32))
            print(log[-1],flush=True)
            while agent.pending:
                await asyncio.sleep(.05)
            await asyncio.sleep(.6)
            while not replies.empty():
                replies.get_nowait()
        assert left.connectionState == right.connectionState == 'connected'
        Path('evidence/rtc.json').write_text(json.dumps(dict(mode='LOCAL_LIVE synthetic loopback',cost=0,interruptions=agent.interruptions,turns=log),indent=2))
        assert all(t['expected']==t['actual'] for t in log)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        await asyncio.gather(left.close(),right.close())

if __name__ == '__main__':
    # Lab-only loopback. Preserve whole DTLS flights larger than 1500 bytes.
    from OpenSSL import SSL
    original = SSL.Connection.bio_read
    def read_flight(connection, size):
        return original(connection, max(size, 65535))
    with patch.object(SSL.Connection,'bio_read',read_flight), patch.object(aioice.ice,'get_host_addresses',return_value=['127.0.0.1']):
        if not __debug__ or sys.argv[1:] not in ([],['--isolated']):
            raise SystemExit('Use normal Python with optional --isolated')
        asyncio.run(run(bool(sys.argv[1:])),loop_factory=asyncio.SelectorEventLoop)
