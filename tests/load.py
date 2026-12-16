from check import *
import os
from gateway import worker,turn,Turn,HTTPException
def task(i):
    start=time.perf_counter()
    x=evt('quote F15 2 each')
    s=api('turn',x)
    assert s['ticket']==x['ticket'] and s['status']=='validated'
    return (time.perf_counter()-start)*1000
t=time.perf_counter()
with cf.ThreadPoolExecutor(4) as pool:
    times=sorted(pool.map(task,range(60)))
elapsed=time.perf_counter()-t
event=evt('quote V20 2 each')
with cf.ThreadPoolExecutor(4) as pool:
    group=list(pool.map(lambda _:api('turn',event),range(12)))
assert len({r['binding'] for r in group})==1
with lab.connect() as db:
    assert db.execute('select count(*) from events_v1 where ticket=%s',(event['ticket'],)).fetchone()[0]==1
os.environ['INTAKE']='off'
try:turn(Turn(**evt()),'caller')
except HTTPException as e:assert e.status_code==503
else:raise AssertionError
for h in [{'Host':'wrong.invalid'},{'Origin':'https://wrong.invalid'}]:
    try:web.urlopen(web.Request(base+'/health',headers=h))
    except web.HTTPError as e:assert e.code==403
    else:raise AssertionError
api('audio',bytes(384045),expected=413)
api('turn',dict(evt(),previous=True),expected=422)
print(json.dumps(dict(samples=60,parallel=4,seconds=elapsed,p50=statistics.median(times),p95=times[56],max_ms=max(times),
    duplicate_requests=12,ledger_entries=1,guard='PASS host origin size intake switch revision type')))
