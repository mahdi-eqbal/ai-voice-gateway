from check import *
ticket=json.loads(Path('evidence/guided-p02.json').read_text())['ticket']
path='history/'+ticket
api(path,expected=403)
api(path,role='verifier',expected=403)
rows=api(path,role='desk')
assert [r['action'] for r in rows]==['draft']*6+['edit','confirm','verify','approve']
assert [r['phase'] for r in rows[:6]]==['product','quantity','readback','readback','readback','review']
for row in rows[:6]:
    assert api('replay/'+row['media'],role='desk')[:4]==b'RIFF'
print('PASS desk-only history, six playable WAV turns, ten revisions, caller and verifier denied')
