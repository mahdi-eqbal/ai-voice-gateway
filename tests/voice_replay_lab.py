from src.mobile_review import append_final,candidate
from pathlib import Path
import json
for stage in ('baseline','retest'):
    path=Path('runtime/voice-check')/(stage+'-text.json')
    turns=[]
    for line in json.loads(path.read_text())[0]['text'].splitlines():
        role,text=line.split(': ',1)
        append_final(turns,{'AI':'assistant','User':'user'}[role],text)
    assert candidate(turns)==dict(sku='F15',quantity=50,unit='each'),stage
    for bad in ['Yes 15 units of filter 15','Yes 50 units of filter 50','Yes 50 units of filter 15 but cancel','Yes 50 units of filter 15 or 50']:
        assert not candidate(turns[:-2]+[('user',bad)])
    assert not candidate(turns[:3]+[('user',turns[3][1].replace('filter 15','filter 50'))]+turns[4:])
    print(stage,'PASS F15 x50 and five unsafe changes rejected')
