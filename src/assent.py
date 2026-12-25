"""Practice only. Extra phrase for a displayed read-back, never a business approval."""
from pathlib import Path
import numpy as np
if __package__:from .acoustic import feature,score
else:from acoustic import feature,score

def build():
    from src.voice import speak
    words=['yes','yes correct','no','not correct','incorrect','no incorrect','cancel','yesterday','do not confirm','please repeat']
    pairs=[(t,feature(speak(t,v)[44:])) for v in [b'en-gb-x-rp',b'en-gb-x-gbcwmd',b'en-us-nyc'] for t in words]
    np.savez('runtime/assent.npz',labels=[t for t,_ in pairs],frames=[f for _,f in pairs])

def check(pcm):
    if __package__:from .checked_speech import checked_decoder
    else:from checked_speech import checked_decoder
    Decoder=checked_decoder()
    d=Decoder(lm=None,fsgusefiller=True,bestpath=False,loglevel='ERROR')
    d.add_jsgf_string('answer','#JSGF V1.0; grammar answer; public <answer> = yes [correct] | no [incorrect] | not correct | incorrect | cancel | yesterday | do not confirm | please repeat | human;')
    d.activate_search('answer')
    d.start_utt();d.process_raw(pcm,False,True);d.end_utt()
    h=d.hyp().hypstr if d.hyp() else ''
    label,sim,gap=score(pcm,'assent')
    return h,label,round(sim,3),round(gap,3)
if __name__=='__main__':build()
