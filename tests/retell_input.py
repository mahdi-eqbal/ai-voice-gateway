"""Build fixed synthetic Retell test tracks; never includes live caller audio."""
import io, wave, sys, hashlib
from pathlib import Path
from src.voice import speak

if sys.argv[1:]==['--clear']:
    old=Path('runtime/rfq-review.wav').read_bytes()
    speech=Path('runtime/vapi-sentences.pcm').read_bytes()
    if (hashlib.sha256(old).hexdigest()!='297361c16d0fe928e14cea3050aa31a40333a927c7f324af906034042e222689'
        or hashlib.sha256(speech).hexdigest()!='d70dc2884e09defe33e476694db18848e2cc60133e17d7e2ab6fbe17025935b0'):
        raise SystemExit('Unexpected synthetic input')
    # Replace only the first ten seconds after the fixed WAV header.
    Path('runtime/rfq-clear.wav').write_bytes(old[:44]+speech[:320000]+old[320044:])
    sys.exit(0)
review = '--review' in sys.argv[1:]
if review:
    phrases = ['quote filter','filter fifteen','fifteen each','change quantity to fifty each',
               "Yes, that's correct. Please send it for operator review."]
    starts = [4,14,23,33,48]
    out = Path('runtime/rfq-review.wav')
else:
    phrases = ['quote filter','filter fifteen','fifteen each','change quantity to fifty each']
    starts = [4,14,23,33]
    out = Path('runtime/rfq-synthetic.wav')
pcm = bytearray(65*32000)
for index, (start, phrase) in enumerate(zip(starts,phrases)):
    with wave.open(io.BytesIO(speak(phrase))) as w:
        assert w.getparams()[:3] == (1,2,16000)
        data = w.readframes(w.getnframes())
        limit = (7 if review and index == len(phrases)-1 else 4) * 32000
        assert 0 < len(data) < limit
        pcm[start*32000:start*32000+len(data)] = data
with wave.open(str(out),'wb') as w:
    w.setparams((1,2,16000,0,'NONE','NONE'))
    w.writeframes(pcm)
print(hashlib.sha256(out.read_bytes()).hexdigest())
