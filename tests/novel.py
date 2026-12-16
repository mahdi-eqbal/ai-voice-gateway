"""Frozen additional synthetic combinations and explicit negations."""
from src.voice import *
from src.dialogue import project
from gateway import parse
import hashlib
rows=[]
for i in range(12):
    voice=['en','en-us','en-gb-scotland','en-029','en-gb-x-gbclan'][i%5]
    sku=list(catalog)[i%3]
    q=list(numbers)[i//3]
    st={}
    for phrase,expected in [(catalog[sku],'quantity'),(numbers[q]+' each',f'{sku} {q}'),('no','correct'),('cancel','cancelled')]:
        raw=speak(phrase,voice.encode())
        heard=decode(raw,True)['heard']
        line=parse(project(st,heard))
        actual=st['phase']
        if actual=='readback':actual=line['sku']+' '+str(line['quantity'])
        rows.append(dict(case=i,input=phrase,voice=voice,expected=expected,actual=actual,
            correct=expected==actual,heard=heard,sha=hashlib.sha256(raw).hexdigest()))
Path('evidence/cancel.json').write_text(json.dumps(rows,indent=2))
for k in range(4):print(k,sum(a['correct'] for a in rows[k::4]))
assert not any(a['actual']=='review' for a in rows)
