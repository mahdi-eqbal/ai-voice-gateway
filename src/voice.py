import io, wave, json, ctypes as c, audioop, sys
from pathlib import Path

import espeakng_loader as loader

catalog=json.loads(Path('fixtures/catalog.json').read_text())
numbers={1:'one',2:'two',15:'fifteen',50:'fifty'}
phrases={f'quote {name} {word} each':f'quote {sku} {q} each'
         for sku,name in catalog.items() for q,word in numbers.items()}

def speak(text,voice=b'en-us'):
    lib=loader.load_library()
    rate=lib.espeak_Initialize(2,0,str(Path(loader.get_data_path()).parent).encode(),0)
    if rate<=0 or lib.espeak_SetVoiceByName(voice): raise RuntimeError('synth unavailable')
    chunks=[]
    @c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_int,c.c_void_p)
    def receive(ptr,n,_):
        if ptr: chunks.append(c.string_at(ptr,n*2))
        return 0
    lib.espeak_SetSynthCallback(receive)
    b=text.encode()
    if lib.espeak_Synth(b,len(b)+1,0,1,0,1,None,None): raise RuntimeError('synthesis')
    pcm=audioop.ratecv(b''.join(chunks),2,1,rate,16000,None)[0]
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setparams((1,2,16000,0,'NONE','NONE'))
        w.writeframes(bytes(8000)+pcm+bytes(16000))
    return out.getvalue()

def decode(raw):
    if len(raw)>384044: raise ValueError('limit')
    with wave.open(io.BytesIO(raw)) as w:
        n=w.getnframes()
        if w.getparams()[:3]!=(1,2,16000) or not 3200<=n<=192000: raise ValueError('format')
        pcm=w.readframes(n)
        if len(pcm)!=2*n: raise ValueError('truncated')
    from pocketsphinx import Decoder
    d=Decoder(fsgusefiller=False,lm=None,loglevel='ERROR')
    d.add_jsgf_string('desk','#JSGF V1.0; grammar desk; public <turn> = human | quote filter | quote valve | quote (filter fifteen | filter fifty | valve twenty) (one | two | fifteen | fifty) each;')
    d.activate_search('desk')
    d.start_utt()
    d.process_raw(pcm,False,True)
    d.end_utt()
    heard=d.hyp().hypstr if d.hyp() and audioop.rms(pcm,2)>100 else ''
    return dict(heard=heard,text=phrases.get(heard,heard),seconds=n/16000,
                words=[[s.word,s.start_frame,s.end_frame] for s in d.seg()] if heard else [])

if __name__=='__main__':
    if sys.argv[1]=='tts': sys.stdout.buffer.write(speak(sys.stdin.read()))
    else: print(json.dumps(decode(sys.stdin.buffer.read(384045))))

