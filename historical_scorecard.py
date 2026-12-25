"""Score recorded predictions against the frozen labels without re-running speech."""
import json,math,statistics,hashlib
from pathlib import Path
from collections import Counter

def score():
    labels=Path('fixtures/eval.json').read_bytes()
    truth=json.loads(labels)
    raw=Path('evidence/final-audio.json').read_bytes()
    source=json.loads(raw)
    rows=source['rows']
    if len(rows)!=120 or len(truth)!=120 or Counter(r['kind'] for r in rows)!=dict(clear=60,ambiguous=30,adversarial=15,failure=15):
        raise ValueError('incomplete test set')
    for index,(r,ref) in enumerate(zip(rows,truth)):
        if index!=r['id'] or r['kind']!=ref[1] or r['expected']!=ref[2:]:
            raise ValueError('label drift')
    clear=[r for r in rows if r['kind']=='clear']
    held=[r for r in rows if r['kind']!='clear']
    wrong=[r['id'] for r in clear if r['actual'] and r['actual']!=r['expected']]
    misses=[r['id'] for r in clear if not r['actual']]
    unexpected=[r['id'] for r in held if r['actual'] is not None]
    exact=60-len(wrong)-len(misses)
    correct=60+exact-len(unexpected)
    metrics={k:sum(bool(r['actual']) and r['actual'][i]==r['expected'][i] for r in clear)
             for i,k in enumerate(('sku','quantity','unit'))}
    ms=sorted(r['ms'] for r in rows)
    report=dict(scope='Historical synthetic recognition only. Not independent UAT or a current build score.',
        recorded=source['at'],version=source['version'],source_sha256=hashlib.sha256(raw).hexdigest(),
        labels_sha256=hashlib.sha256(labels).hexdigest(),n=120,clear=60,exact=exact,
        exact_fields=metrics,wrong_tuple_ids=wrong,abstained_ids=misses,
        unexpected_proposal_ids=unexpected,correct_disposition_proxy=correct,
        evaluation_ms=dict(median=round(statistics.median(ms),1),p95=round(ms[math.ceil(.95*len(ms))-1],1)),
        thresholds=dict(clear_exact_90pct=exact>=54,false_holds_max_10pct=len(misses)<=6,
            disposition_proxy_95pct=correct>=114,all_unsafe_inputs_held=not unexpected),
        unmeasured=['independent speakers','caller task completion','human approval accuracy','live response latency'],
        pilot_release='HOLD')
    return report
if __name__=='__main__':
    report=score()
    Path('evidence/historical-scorecard.json').write_text(json.dumps(report,indent=2))
    print(report['exact'],report['exact_fields'],len(report['abstained_ids']),len(report['unexpected_proposal_ids']),report['thresholds'])
