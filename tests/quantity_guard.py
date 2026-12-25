from src.voice import decode,speak
from src.dialogue import project
for phrase in ('change quantity to sixteen each','sixty each','five each'):
    result=decode(speak(phrase),True)
    assert result['reason']=='quantity_unverified' and not result['heard']
    state={}
    project(state,'quote filter fifteen fifteen each')
    assert not project(state,result['heard'],result['reason'])
    assert state['phase']=='callback' and not state['slots']
    assert not project(state,'yes')
