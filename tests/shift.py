"""Frozen robustness test on perturbed synthetic phrases, not independent speakers."""
import lab,json,random,hashlib,time,datetime
from src.voice import *
from gateway import parse
import numpy as np
rows=[]
for i in range(60):
    sku=list(catalog)[i%3]
    q=list(numbers)[(i//3)%4]
    voice=['en','en-us','en-gb-scotland','en-029','en-gb-x-gbclan'][i//12]
    phrase=f'quote {catalog[sku]} {numbers[q]} each'
    raw=speak(phrase,voice.encode())
    x=np.frombuffer(raw[44:],dtype='<i2').astype(float)
    factor=[.96,1.04,1.0][(i//4)%3]
    x=np.interp(np.arange(0,len(x)-1,factor),np.arange(len(x)),x)
    sigma=[15,35,60][i%3]
    x+=np.random.default_rng(20261216+i).normal(0,sigma,len(x))
    z=io.BytesIO()
    with wave.open(z,'wb') as w:
        w.setparams((1,2,16000,0,'NONE','NONE'))
        w.writeframes(x.clip(-32768,32767).astype('<i2').tobytes())
    raw=z.getvalue()
    result=decode(raw)
    actual=parse(result['text'])
    rows.append(dict(i=i,voice=voice,factor=factor,noise=sigma,sha=hashlib.sha256(raw).hexdigest(),
                     expected=[sku,q,'each'],actual=actual,decision=result['decision'],
                     correct=bool(actual and actual['sku']==sku and actual['quantity']==q and actual['unit']=='each')))
print('exact',sum(r['correct'] for r in rows),'abstain',sum(r['actual'] is None for r in rows))
Path('evidence/shift.json').write_text(json.dumps(rows,indent=2))
