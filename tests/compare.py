import lab, time,json,datetime
from src.template import Engine
from src.voice import *
from gateway import parse,turn,Turn,Jsonb,digest,uuid4
engine=Engine()
rows=[]
for row in json.loads(Path('evidence/eval.json').read_text())['rows']:
    if row['kind']=='failure':continue
    e=row['expected']
    text=f'quote {catalog[e[0]]} {numbers[e[1]]} each' if row['kind']=='clear' else e[0]
    raw=speak(text,row['voice'].encode())
    t=time.perf_counter()
    proposal=engine.recognize(raw)
    ms=(time.perf_counter()-t)*1000
    started=time.perf_counter()
    ps=parse(decode(raw)['text'])
    ps_ms=(time.perf_counter()-started)*1000
    ps_tuple=[ps[k] for k in ('sku','quantity','unit')] if ps else None
    media=uuid4()
    with lab.connect() as db:
        db.execute("insert into media_v1 values(%s,'caller',%s,%s,%s,now())",
                   (media,digest(raw),raw,Jsonb(dict(text=proposal,engine='dtw-v1'))))
    state=turn(Turn(event=uuid4(),ticket=uuid4(),previous=0,action='draft',media=media),'caller')
    assert state['status'] in ['audio_hold','callback']
    f=state['fields']
    actual=[f[k] for k in ('sku','quantity','unit')] if f else None
    rows.append(dict(id=row['id'],sha=digest(raw),original_bytes=digest(raw)==row['hash'],ps=ps_tuple,ps_ms=ps_ms,ps_correct=ps_tuple==e if row['kind']=='clear' else not ps_tuple,ticket=state['ticket'],ms=ms,
        status=state['status'],actual=actual,correct=actual==e if row['kind']=='clear' else not actual))
Path('evidence/dtw.json').write_text(json.dumps(dict(source='synthetic local template DTW',cost=0,at=datetime.datetime.now(datetime.UTC).isoformat(),rows=rows),indent=2))
print('DTW',sum(x['correct'] for x in rows[:60]),'/60 clear',sum(x['correct'] for x in rows[60:]),'/45 abstain',sum(x['ps_correct'] for x in rows[:60]),'paired PS clear')

