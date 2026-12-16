import lab,random,time,datetime,json,hashlib,psutil,subprocess
from src.voice import *
from gateway import parse
voices={'en-gb':'en','en-sc':'en-gb-scotland','en-westindies':'en-029','en-uk-north':'en-gb-x-gbclan'}
folder=Path('runtime/paired')
folder.mkdir(exist_ok=True)
rows=[]
for i,(v,kind,*expected) in enumerate(json.loads(Path('fixtures/eval.json').read_text())):
    voice=voices.get(v,v)
    text=f'quote {catalog[expected[0]]} {numbers[expected[1]]} each' if kind=='clear' else expected[0]
    path=folder/f'{i}.wav'
    if not path.exists():
        raw=speak(text,voice.encode())
        if kind=='failure':
            raw={'empty':b'','corrupt':b'bad','noise':raw[:44]+random.Random(i).randbytes(len(raw)-44),
                 'silence':raw[:44]+bytes(len(raw)-44),'truncated':raw[:100]}[text]
        path.write_bytes(raw)
    raw=path.read_bytes()
    start=time.perf_counter()
    try: result=decode(raw)['text']
    except (ValueError,wave.Error,EOFError):result=''
    fields=parse(result)
    actual=[fields[k] for k in ('sku','quantity','unit')] if fields else None
    rows.append(dict(id=i,voice=voice,kind=kind,expected=expected,actual=actual,
        correct=actual==expected if kind=='clear' else actual is None,
        hash=hashlib.sha256(raw).hexdigest(),ms=(time.perf_counter()-start)*1000))
report=dict(at=datetime.datetime.now(datetime.UTC).isoformat(),peak=psutil.Process().memory_info().peak_wset,
            source='synthetic local recognition only',version=hashlib.sha256(Path('src/voice.py').read_bytes()).hexdigest(),cost=0,rows=rows)
Path('evidence/'+sys.argv[1]+'.json').write_text(json.dumps(report,indent=2))
for kind in ['clear','ambiguous','adversarial','failure']:
    group=[r for r in rows if r['kind']==kind]
    print(kind,sum(r['correct'] for r in group),len(group))
