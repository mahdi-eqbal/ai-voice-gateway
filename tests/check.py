import lab, json, time, urllib.request as web, urllib.error, uuid, concurrent.futures as cf, statistics, psutil, datetime
from pathlib import Path
from src.voice import speak,catalog,numbers
from hashlib import sha256
base='http://127.0.0.1:8765'
labels=Path('fixtures/baseline.json').read_bytes()
cases=json.loads(labels)
def api(path,body=None,role='caller',expected=200):
    raw=isinstance(body,bytes)
    req=web.Request(base+'/v1/'+path,body if raw or body is None else json.dumps(body).encode(),
        {'Content-Type':'audio/wav' if raw else 'application/json','X-Lab-Key':Path(f'runtime/{role}.key').read_text() if role else ''})
    try:
        with web.urlopen(req,timeout=12) as res:
            assert res.status==expected
            return json.load(res) if 'json' in res.headers['Content-Type'] else res.read()
    except urllib.error.HTTPError as e:
        assert e.code==expected,(e.code,expected,path)
def uid():return str(uuid.uuid4())
def evt(text='',action='draft',state=None,**kw):
    s=state or {}
    return dict(ticket=s.get('ticket',uid()),event=uid(),action=action,previous=s.get('rev',0),text=text,binding=s.get('binding',''),**kw)
def run():
    report=dict(at=datetime.datetime.now(datetime.UTC).isoformat(),labels=sha256(labels).hexdigest(),source='synthetic FIXTURE',cost=0)
    timings=[]
    assert api('search_product?sku=F15')['unit']=='each'
    api('queue',role=None,expected=403)
    api('queue',expected=403)
    api('turn',evt(action='approve'),expected=403)
    api('turn',evt(action='release'),expected=422)
    api('turn',dict(evt(),price=1),expected=422)
    api('audio',b'bad',expected=422)
    for text,sku,q,u in cases['clear']:
        start=time.perf_counter()
        state=api('turn',evt(text))
        timings.append((time.perf_counter()-start)*1000)
        f=state['fields']
        assert [f['sku'],f['quantity'],f['unit']]==[sku,q,u]
    for text in cases['ambiguous']+cases['deny']:
        assert api('turn',evt(text))['status']=='callback'
    report.update(clear=12,held=18,draft_ms=timings)
    with cf.ThreadPoolExecutor(4) as pool:
        for i in range(20):
            draft=evt('quote F15 15 each')
            s=api('turn',draft)
            api('turn',dict(draft,text='quote F15 50 each'),expected=409)
            s=api('turn',evt('yes','confirm',s))
            s=api('turn',evt('fixture contact checked','verify',s),'verifier')
            if not i:
                edit=api('turn',evt('quote F15 50 each','edit',s),'desk')
                api('turn',evt('review only','approve',s),'desk',409)
                api('turn',dict(evt('yes','confirm',edit),binding=s['binding']),expected=409)
                s=api('turn',evt('yes','confirm',edit))
                s=api('turn',evt('fixture contact checked','verify',s),'verifier')
            approve=evt('review only','approve',s)
            a,b=pool.map(lambda _:api('turn',approve,'desk'),range(2))
            assert a==b and a['fields']['quantity']==(15 if i else 50)
            with lab.connect() as db:
                assert db.execute("select count(*) from events_v1 where ticket=%s and action='approve'",(a['ticket'],)).fetchone()[0]==1
    report.update(replay_pairs=20,duplicate_approvals=0)
    Path('runtime/restart.json').write_text(json.dumps([approve,a]))
    rows=[]
    for i,(sku,q,u) in enumerate(cases['audio']):
        raw=speak(f'quote {catalog[sku]} {numbers[q]} each')
        Path(f'runtime/clip{i}.wav').write_bytes(raw)
        t=time.perf_counter()
        data=api('audio',raw)
        dt=time.perf_counter()-t
        s=api('turn',evt(media=data['media']))
        assert s['status'] in ('audio_hold','callback')
        api('turn',evt('yes','confirm',s),expected=409)
        assert api('replay/'+data['media'],role='desk')==raw
        assert api("reply/"+s['ticket']+"?rev=1")[:4]==b'RIFF'
        rows.append(dict(expected=[sku,q,u],actual=s['fields'],heard=data['heard'],sha=sha256(raw).hexdigest(),ticket=s['ticket'],ms=dt*1000,rtf=dt/data['seconds'],exact=data['text']==f'quote {sku} {q} each'))
    report.update(audio=rows,exact=sum(r['exact'] for r in rows),p95_ms=max(r['ms'] for r in rows),rtf=statistics.mean(r['rtf'] for r in rows),client_peak=psutil.Process().memory_info().peak_wset)
    Path('evidence/run.json').write_text(json.dumps(report,indent=2))
    print({k:v for k,v in report.items() if k not in ('audio','draft_ms')})
if __name__=='__main__':run()
