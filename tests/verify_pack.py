"""Check evidence relationships without touching a running system."""
from pathlib import Path
import json, hashlib,statistics
root=Path(__file__).resolve().parents[1]
def read(name):return json.loads((root/name).read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
labels=read('fixtures/baseline.json')
run=read('evidence/run.json')
assert run['labels']==sha(root/'fixtures/baseline.json')
assert run['duplicate_approvals']==0 and run['replay_pairs']==20
rows=read('evidence/latency.json')['rows']
assert len(rows)==len(labels['audio'])==10
hits=sum(f'{sku} × {q} {unit}' in r['display'] and 'audio_hold' in r['display'] for r,(sku,q,unit) in zip(rows,labels['audio']))
assert hits==10
assert len(read('evidence/eval.json')['rows'])==120
case=read('evidence/browser_p02.json')
assert case['status']=='hold' and not case['counts']['orders'] and not case['counts']['outbox']
line=case['parsed_line']
assert [line['part'],line['qty'],line['unit']]==[case['fields'][k] for k in ('sku','quantity','unit')]
assert case['ticket'][:8] in (root/'evidence/worklet.txt').read_text(encoding='utf-8')
print('PASS linked browser evidence, audio holds, exact P02 line and zero orders')
print('p50',statistics.median(r['speechEndToPlaying'] for r in rows))
