"""Build a one-shot synthetic test track from fixed phrases only."""
import io, wave, json, hashlib
from pathlib import Path
from src.voice import speak

phrases = ['quote filter','filter fifteen','fifteen each','change quantity to fifty each']
starts = [4,14,23,33]
pcm = bytearray(65*32000)
for start, phrase in zip(starts,phrases):
    with wave.open(io.BytesIO(speak(phrase))) as w:
        assert w.getparams()[:3] == (1,2,16000)
        data = w.readframes(w.getnframes())
        assert 0 < len(data) < 4*32000
        pcm[start*32000:start*32000+len(data)] = data
out = Path('runtime/rfq-synthetic.wav')
with wave.open(str(out),'wb') as w:
    w.setparams((1,2,16000,0,'NONE','NONE'))
    w.writeframes(pcm)
print(hashlib.sha256(out.read_bytes()).hexdigest())
