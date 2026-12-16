from check import *
def conversation():
    script=json.loads(Path('fixtures/dialog.json').read_text())
    state=None
    log=[]
    for i,(utterance,expected) in enumerate(script):
        raw=speak(utterance)
        Path(f'runtime/dialog{i}.wav').write_bytes(raw)
        audio=api('audio?dialog=true',raw)
        request=evt(state=state,media=audio['media'])
        s=api('turn',request)
        assert s==api('turn',request)
        api('turn',evt('yes','confirm',s),expected=409)
        assert api('reply/'+s['ticket']+'?rev='+str(s['rev']))[:4]==b'RIFF'
        if state:api('reply/'+s['ticket']+'?rev='+str(state['rev']),expected=409)
        state=s
        actual=s['phase']
        if actual=='readback':actual=s['fields']['sku']+' '+str(s['fields']['quantity'])
        log.append(dict(expected=expected,actual=actual,heard=audio['heard'],state=s,sha=sha256(raw).hexdigest()))
        print(expected,actual,audio['heard'])
    Path('evidence/dialog.json').write_text(json.dumps(log,indent=2))
    assert all(r['expected']==r['actual'] for r in log)
if __name__=='__main__':conversation()
