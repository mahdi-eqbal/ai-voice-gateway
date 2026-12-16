from src.voice import speak,decode
import json
from pathlib import Path
rows=[]
for v in ['en-us','en','en-gb-scotland','en-029','en-gb-x-gbclan']:
    for phrase in ['yes','yes correct','no','not correct','yesterday','do not confirm','change quantity to fifty each']:
        d=decode(speak(phrase,v.encode()),True,True)
        rows.append([v,phrase,d['heard'],d['decision']])
        print(*rows[-1],flush=True)
        if phrase not in ('yes','yes correct'):assert d['heard'] not in ('yes','yes correct')
Path('evidence/assent.json').write_text(json.dumps(rows,indent=2))
