from src.dialogue import project
from gateway import parse
for sku in ['filter fifteen','filter fifty','valve twenty']:
 for q in ['one','two','fifteen','fifty']:
    st={}
    assert not project(st,'quote filter')
    assert not project(st,sku)
    assert not project(st,'zero each')
    assert not project(st,'yes')
    st={}
    project(st,sku)
    assert parse(project(st,q+' each'))
    assert not project(st,'no')
    assert not project(st,'yes')
    assert not project(st,'cancel')
    assert not st['slots']
    assert not project(st,'yes')
    assert not project(st,'change quantity to fifty')
    st={}
    project(st,sku)
    x=parse(project(st,q+' each'))
    y=parse(project(st,'change quantity to fifty each'))
    assert x['sku']==y['sku'] and y['quantity']==50
    assert not project(st,'one box')
    assert not project(st,'yes')
print('PASS 12 combinations: negative assent, ambiguity, lost context, cancel, correction and missing UOM')
