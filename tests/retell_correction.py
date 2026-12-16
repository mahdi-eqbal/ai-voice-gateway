"""Local replay of a normalized synthetic omission. No vendor request."""
from src.dialogue import project

def readback():
    state = {}
    for phrase in ('quote filter','filter fifteen','fifteen each'):
        project(state, phrase)
    assert state['phase']=='readback'
    return state

for correction,sku,count in [('change quantity to fifty each','F15',50),
                              ('change product to filter fifty','F50',15)]:
    state = readback()
    before = state['slots'].copy()
    assert project(state,'change one to the fifty')==''
    assert state['slots']==before and state['phase']=='retry'
    assert project(state,correction)==f'quote {sku} {count} each'
    assert state['phase']=='readback'
state = readback()
project(state,'change one to the fifty')
assert project(state,'yes')=='' and state['phase']=='callback'
print('PASS: ambiguous correction held, isolated corrections, no stale assent')
