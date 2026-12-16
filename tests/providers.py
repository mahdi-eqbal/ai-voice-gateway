from check import api
from src.provider_lookup import replay
import json
from pathlib import Path

def envelope(provider,name,args):
    if provider=='retell':
        return dict(name=name,args=args)
    tool=dict(id='test-1',type='function',function=dict(name=name,arguments=args))
    return dict(message=dict(type='tool-calls',toolCallList=[tool]))

report = dict(mode='FIXTURE projected tool requests + LOCAL_LIVE Gateway',cost=0)
for provider in ('retell','vapi'):
    rows = []
    for sku in ('F15','F50','V20'):
        req=envelope(provider,'search_product',dict(sku=sku))
        result=replay(provider,req,lambda s:api('search_product?sku='+s))
        if provider=='vapi':
            assert result['results'][0]['toolCallId']=='test-1'
            result=json.loads(result['results'][0]['result'])
        assert result['sku']==sku and set(result)=={'sku','name','unit'}
        rows.append(result)
    blocked=0
    for name,args in [('approve',dict(sku='F15')),('search_product',dict(sku='F15',role='desk')),
                      ('search_product',dict(sku='F15&price=0')),('search_product',dict(sku='unknown'))]:
        try:
            replay(provider,envelope(provider,name,args),lambda s:1/0)
        except ValueError:
            blocked+=1
    assert blocked==4
    report[provider]=dict(products=rows,blocked=blocked)
assert report['vapi']==report['retell']
Path('evidence/providers.json').write_text(json.dumps(report,indent=2))
print('6 live local reads, 8 rejected fixtures')

