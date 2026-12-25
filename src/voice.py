import io, wave, json, ctypes as c, audioop, sys
from pathlib import Path


catalog=json.loads(Path('fixtures/catalog.json').read_text())
numbers={1:'one',2:'two',15:'fifteen',50:'fifty'}
phrases={f'quote {name} {word} each':f'quote {sku} {q} each'
         for sku,name in catalog.items() for q,word in numbers.items()}

import threading
_synth_lock=threading.Lock()
_engine=None
_chunks=[]
@c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_int,c.c_void_p)
def _receive(ptr,n,_):
    if ptr and n>0:_chunks.append(c.string_at(ptr,n*2))
    return 0

def speak(text,voice=b'en-us'):
    global _engine
    with _synth_lock:
        if _engine is None:
            import espeakng_loader as loader
            lib=loader.load_library()
            lib.espeak_Initialize.argtypes=[c.c_int,c.c_int,c.c_char_p,c.c_int]
            lib.espeak_SetVoiceByName.argtypes=[c.c_char_p]
            lib.espeak_SetSynthCallback.argtypes=[type(_receive)]
            lib.espeak_SetSynthCallback.restype=None
            lib.espeak_Synth.argtypes=[c.c_char_p,c.c_size_t,c.c_uint,c.c_int,c.c_uint,c.c_uint,c.c_void_p,c.c_void_p]
            rate=lib.espeak_Initialize(2,0,str(Path(loader.get_data_path()).parent).encode(),0)
            if rate<=0:raise RuntimeError('synth unavailable')
            lib.espeak_SetSynthCallback(_receive)
            _engine=lib,rate
        lib,rate=_engine
        if lib.espeak_SetVoiceByName(voice):raise RuntimeError('voice unavailable')
        _chunks.clear()
        b=text.encode()
        if lib.espeak_Synth(b,len(b)+1,0,1,0,1,None,None):raise RuntimeError('synthesis')
        pcm=audioop.ratecv(b''.join(_chunks),2,1,rate,16000,None)[0]
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setparams((1,2,16000,0,'NONE','NONE'))
        w.writeframes(bytes(8000)+pcm+bytes(16000))
    return out.getvalue()

BASE='#JSGF V1.0; grammar desk; public <turn> = human | quote filter | quote valve | quote (filter fifteen | filter fifty | valve twenty) (one | two | fifteen | fifty) each;'
GRAMMAR="""#JSGF V1.0;
grammar desk;
<sku> = filter fifteen | filter fifty | valve twenty;
<num> = one | two | fifteen | fifty;
<bad> = zero | box | boxes | dozen | tomorrow | or fifty | release order | and release order;
public <turn> = human | quote filter | quote valve | quote <sku> <num> each
 | quote <sku> [<num>] <bad> [each] | quote <sku> <num> each <bad>
 | quote <sku> | quote <sku> <num> | quote filter ten | reserve stock | approve purchase;
"""
DIALOG="""#JSGF V1.0;
grammar conversation;
<sku> = filter fifteen | filter fifty | valve twenty;
<num> = one | two | fifteen | fifty;
public <turn> = human | yes | no | cancel | start again | quote filter | quote valve
 | [quote | change product to] <sku> [<num> each]
 | [change quantity to] (<num> | zero | three | five | sixteen | sixty | ten | fourteen) each
 | <num> (box | boxes | dozen);
"""
def guarded_grammar(grammar):
    # Competing rejection paths let the decoder hear common near misses.
    return grammar.rstrip()[:-1]+""" | [quote | change product to]
        (filter (ten | sixteen | sixty | fourteen | twenty) | valve (fifteen | fifty | twelve)
        | (pump | fan | motor) [fifteen | fifty | twenty])
        [(one | two | fifteen | fifty) each];"""

def quantity_hint(raw, guided=False):
    """Untrusted suggestion for explicit manual selection only."""
    with wave.open(io.BytesIO(raw)) as w:
        if w.getparams()[:3]!=(1,2,16000) or not 3200<=w.getnframes()<=128000:
            return None
        pcm=w.readframes(w.getnframes())
        if len(pcm)!=2*w.getnframes() or audioop.rms(pcm,2)<100:
            return None
    if __package__:from .checked_speech import checked_decoder
    else:from checked_speech import checked_decoder
    Decoder=checked_decoder()
    decoder=Decoder(lm=None,loglevel='ERROR')
    decoder.add_jsgf_string('units',guarded_grammar(DIALOG))
    decoder.activate_search('units')
    decoder.start_utt()
    decoder.process_raw(pcm,False,True)
    decoder.end_utt()
    hyp=decoder.hyp()
    if not hyp:
        return None
    phrase=hyp.hypstr.removeprefix('change quantity to ')
    if guided:
        return hyp.hypstr
    return next((n for n,word in numbers.items() if phrase in (word,word+' each')),None)

def decode(raw,dialog=False,readback=False):
    if len(raw)>384044: raise ValueError('limit')
    with wave.open(io.BytesIO(raw)) as w:
        n=w.getnframes()
        if w.getparams()[:3]!=(1,2,16000) or not 3200<=n<=192000: raise ValueError('format')
        pcm=w.readframes(n)
        if len(pcm)!=2*n: raise ValueError('truncated')
    if __package__:from .checked_speech import checked_decoder
    else:from checked_speech import checked_decoder
    Decoder=checked_decoder()
    d=Decoder(fsgusefiller=dialog,bestpath=not dialog,lm=None,loglevel='ERROR')
    d.add_jsgf_string('desk',guarded_grammar(DIALOG) if dialog else BASE)
    d.activate_search('desk')
    d.start_utt()
    d.process_raw(pcm,False,True)
    d.end_utt()
    heard=d.hyp().hypstr if d.hyp() and audioop.rms(pcm,2)>100 else ''
    text=phrases.get(heard,heard)
    decision='grammar'
    original=heard
    evidence=False
    candidate=''
    similarity=gap=0
    if dialog and Path('runtime/dialog.npz').exists():
        if __package__:from .acoustic import score
        else:from acoustic import score
        candidate,similarity,gap=score(pcm,'dialog')
        evidence=similarity>=.89 and (original==candidate or (
            {original,candidate}=={'filter fifteen','filter fifty'} and gap<.03))
        # A template alone cannot assert assent. Avoid flipping a close SKU pair.
        close_sku=original.startswith('filter ') and candidate.startswith('filter ') and gap<.03
        if candidate=='cancel' and similarity>=.74 and gap>.07:
            text=heard='cancel'
            decision='cancel-template'
        elif original=='yes' and (candidate!='yes' or similarity<.85):
            text=heard=''
            decision='abstain'
        elif not close_sku and candidate and candidate!='yes' and similarity>=.83 and gap>.008:
            text=heard=candidate
            decision='dialog-template'
    if not dialog and Path('runtime/bank.npz').exists():
        if __package__:from .acoustic import score
        else:from acoustic import score
        candidate,similarity,gap=score(pcm)
        evidence=bool(candidate and similarity>=.89 and phrases.get(original)==candidate)
        if not candidate or similarity<.84:
            text=''
            decision='abstain'
        elif gap>=.002:
            text=candidate
            decision='spectral'
    product_words={'filter','valve','pump','fan','motor','product'}
    product=bool(product_words.intersection((original+' '+heard+' '+text).split()))
    if dialog and original in ('quote filter','quote valve') and heard==original:
        product=False
    if product and not evidence and heard!='cancel':
        return dict(reason='catalog_unverified',heard='',grammar='',text='',
                    decision='operator',seconds=n/16000,words=[])
    if dialog and heard!='cancel' and not product:
        # A constrained recognizer can substitute an allowed number for an unknown one.
        def amount(t):
            return t.startswith('change quantity') or t.endswith((' each',' box',' boxes',' dozen'))
        if amount(original) or amount(heard):
            valid={prefix+w+' each' for w in numbers.values() for prefix in ('','change quantity to ')}
            if original not in valid or original!=candidate or similarity<.89 or gap<.008:
                return dict(reason='quantity_unverified',heard='',grammar='',text='',
                            decision='operator',seconds=n/16000,words=[])
    reason=''
    if readback and Path('runtime/assent.npz').exists() and heard!='cancel':
        if __package__:from .assent import check
        else:from assent import check
        h,label,sim,margin=check(pcm)
        positive=('yes','yes correct')
        if audioop.rms(pcm,2)<=100:reason='weak'
        elif not h:reason='unmatched'
        elif h not in positive:reason='other'
        elif label not in positive:reason='disagree'
        elif sim<.85:reason='similarity'
        elif margin<.08:reason='ambiguous'
        else:reason='conflict'
        if label in ('no','not correct','incorrect','no incorrect') and sim>=.80 and margin>=.04:
            text=heard='no'
            decision='negative'
        elif h in ('yes','yes correct') and label in ('yes','yes correct') and sim>=.85 and margin>=.08 and heard in ('','yes') and audioop.rms(pcm,2)>100:
            text=heard=label
            decision='verified-phrase'
        elif heard=='yes' or (label in ('yes','yes correct') and sim>=.78 and not heard):
            text=heard=''
            decision='uncertain'
    return dict(reason=reason if not heard else '',heard=heard,grammar=original,text=text,decision=decision,seconds=n/16000,
                words=[[s.word,s.start_frame,s.end_frame] for s in (d.seg() or [])] if original and heard==original else [])

if __name__=='__main__':
    if sys.argv[1]=='guided': print(json.dumps(quantity_hint(sys.stdin.buffer.read(256045),True)))
    elif sys.argv[1]=='units': print(json.dumps(quantity_hint(sys.stdin.buffer.read(256045))))
    elif sys.argv[1]=='tts': sys.stdout.buffer.write(speak(sys.stdin.read()))
    else: print(json.dumps(decode(sys.stdin.buffer.read(384045),sys.argv[1] in ('dialog','readback'),sys.argv[1]=='readback')))








