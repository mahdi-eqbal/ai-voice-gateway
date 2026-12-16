"""Local closed-set reranker. Never a source of approval."""
import numpy as np
from pathlib import Path
from functools import lru_cache

def feature(pcm):
    x=np.frombuffer(pcm,dtype='<i2').astype(float)
    ids=np.flatnonzero(abs(x)>200)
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
    bank=[(txt,feature(speak(t,v)[44:])) for v in [b'en-gb-x-rp',b'en-gb-x-gbcwmd',b'en-us-nyc'] for t,txt in phrases.items()]
    from src.voice import catalog
    for v in [b'en-gb-x-rp',b'en-gb-x-gbcwmd',b'en-us-nyc']:
        for name in catalog.values():
            bank.append(('',feature(speak(f'quote {name} zero each',v)[44:])))
    np.savez('runtime/bank.npz',labels=[t for t,_ in bank],frames=[m for _,m in bank])

@lru_cache(maxsize=1)
def bank():
    with np.load('runtime/bank.npz',allow_pickle=False) as data:return data['labels'],data['frames']

def score(pcm):
    x=feature(pcm)
    if x is None:return '',0,0
    labels,y=bank()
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

