"""Local closed-set reranker. Never a source of approval."""
import numpy as np
from pathlib import Path
from functools import lru_cache

def feature(pcm):
    x=np.frombuffer(pcm,dtype='<i2').astype(float)
    # Robust floor from quiet 10 ms frames. Reject isolated noise peaks.
    rms=np.sqrt(np.mean(x[:len(x)//160*160].reshape(-1,160)**2,axis=1))
    noise=np.percentile(rms,10)
    ids=np.flatnonzero(abs(x)>max(200,noise*5))
    if len(ids)<80 or ids[-1]-ids[0]<3200:return None
    x=np.pad(x[ids[0]:ids[-1]+1],256)
    windows=np.lib.stride_tricks.sliding_window_view(x,512)[::80]
    spectrum=np.abs(np.fft.rfft(windows*np.hanning(512)))[:,1:241]
    a=np.log1p(spectrum.reshape(len(windows),20,12).mean(-1))
    a-=a.mean(1,keepdims=True)
    a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-8
    return a[np.linspace(0,len(a)-1,160).astype(int)].astype('float32')

def build():
    from src.voice import phrases,speak
    from src.voice import catalog
    import audioop
    samples=list(phrases.items())+[(f'quote {name} zero each','') for name in catalog.values()]
    items=[(txt,speak(t,v)[44:]) for group in (samples[:len(phrases)],samples[len(phrases):]) for v in [b'en-gb-x-rp',b'en-gb-x-gbcwmd',b'en-us-nyc'] for t,txt in group]
    from src.voice import numbers
    instructions=['quote filter','quote valve','yes','no','cancel','start again','human','zero each']
    instructions.extend(prefix+name for name in catalog.values() for prefix in ('','quote ','change product to '))
    instructions.extend(prefix+num+' each' for num in numbers.values() for prefix in ('','change quantity to '))
    instructions.extend(num+' '+unit for num in numbers.values() for unit in ('box','boxes','dozen'))
    commands=[(t,feature(speak(t,v)[44:])) for v in [b'en-gb-x-rp',b'en-gb-x-gbcwmd',b'en-us-nyc'] for t in instructions]
    tmp=Path('runtime/dialog.tmp.npz')
    np.savez(tmp,labels=[t for t,_ in commands],frames=[m for _,m in commands])
    tmp.replace('runtime/dialog.npz')
    def narrow(b):
        wire=audioop.lin2ulaw(audioop.ratecv(b,2,1,16000,8000,None)[0],2)
        return audioop.ratecv(audioop.ulaw2lin(wire,2),2,1,8000,16000,None)[0]
    rng=np.random.default_rng(20261216)
    def noisy(b):
        x=np.frombuffer(b,dtype='<i2').astype(float)
        return (x+rng.normal(0,40,len(x))).clip(-32768,32767).astype('<i2').tobytes()
    for name,transform in [('phone',narrow),('noisy',noisy),('bank',lambda b:b)]:
        path=Path(f'runtime/{name}.npz')
        tmp=path.with_suffix('.tmp.npz')
        np.savez(tmp,labels=[t for t,_ in items],frames=[feature(transform(b)) for _,b in items])
        tmp.replace(path)

@lru_cache(maxsize=3)
def bank(channel):
    with np.load(f'runtime/{channel}.npz',allow_pickle=False) as data:return data['labels'],data['frames']

def score(pcm,channel=None):
    x=feature(pcm)
    if x is None:return '',0,0
    if channel is None:
        raw=np.frombuffer(pcm,dtype='<i2').astype(float)
        rms=np.sqrt(np.mean(raw[:len(raw)//160*160].reshape(-1,160)**2,axis=1))
        # Linear 8-to-16 kHz interpolation leaves every other sample at the midpoint.
        residual=np.abs(raw[1:-1:2][:len(raw[2::2])]-(raw[:-2:2]+raw[2::2])/2)
        if len(residual) and np.mean(residual)<1 and np.std(raw)>100:channel='phone'
        elif np.percentile(rms,10)>8:channel='noisy'
        else:channel='bank'
    labels,y=bank(channel)
    # Symmetric matching within three normalized frames on each side.
    forward=np.full(y.shape[:2],-1,dtype='float32')
    reverse=forward.copy()
    for delta in range(-3,4):
        left=slice(max(0,delta),min(160,160+delta))
        right=slice(max(0,-delta),min(160,160-delta))
        sim=np.einsum('ijk,jk->ij',y[:,left],x[right])
        forward[:,left]=np.maximum(forward[:,left],sim)
        reverse[:,right]=np.maximum(reverse[:,right],sim)
    scores=(forward.mean(1)+reverse.mean(1))/2
    i=scores.argmax()
    return str(labels[i]),float(scores[i]),float(scores[i]-scores[labels!=labels[i]].max())
if __name__=='__main__':build()


