"""Closed-set signal matching experiment, synthetic templates only."""
import numpy as np
from src.voice import speak,phrases
def features(raw):
    x=np.frombuffer(raw[44:],dtype='<i2').astype(float)
    frames=np.lib.stride_tricks.sliding_window_view(x,512)[::400]
    active=np.flatnonzero(np.max(np.abs(frames),axis=1)>200)
    if len(active)<8:return None
    frames=frames[active[0]:active[-1]+1]
    spectrum=np.abs(np.fft.rfft(frames*np.hanning(512)))[:,1:241]
    bands=np.log1p(spectrum.reshape(len(frames),24,10).mean(2))
    centered=bands-bands.mean(1,keepdims=True)
    return centered/(np.linalg.norm(centered,axis=1,keepdims=True)+1e-8)
def distance(x,y):
    # Dynamic Time Warping. Accumulate local cost along monotonic paths.
    cost=1-x@y.T
    prev=np.full(len(y)+1,np.inf)
    prev[0]=0
    for row in cost:
        cur=[np.inf]
        for j,c in enumerate(row):
            cur.append(c+min(prev[j],prev[j+1]+.05,cur[j]+.05))
        prev=cur
    return prev[-1]/max(len(x),len(y))
class Engine:
    def __init__(self):
        self.templates={text:features(speak(phrase,b'en-gb-x-rp')) for phrase,text in phrases.items()}
    def recognize(self,raw):
        x=features(raw)
        if x is None:return ''
        ranks=sorted((distance(x,y),text) for text,y in self.templates.items())
        score,proposal=ranks[0]
        return proposal if score<.32 and ranks[1][0]-score>.008 else ''
