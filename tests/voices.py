from src.voice import *
from src.dialogue import project
from gateway import parse
import hashlib
rows=[]
for voice in ['en-us','en','en-gb-scotland','en-029','en-gb-x-gbclan']:
    st={}
    for phrase,label in json.loads(Path('fixtures/dialog.json').read_text()):
        raw=speak(phrase,voice.encode())
        heard=decode(raw,True)['heard']
        line=parse(project(st,heard))
        actual=st['phase']
        if actual=='readback':actual=line['sku']+' '+str(line['quantity'])
        rows.append(dict(voice=voice,input=phrase,heard=heard,actual=actual,expected=label,correct=label==actual,sha=hashlib.sha256(raw).hexdigest()))
    print(voice,sum(r['correct'] for r in rows[-7:]))
Path('evidence/voices.json').write_text(json.dumps(rows,indent=2))
