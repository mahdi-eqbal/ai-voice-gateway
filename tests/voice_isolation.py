from vapi_voice_check import config, settings
from vapi_synthetic import BODY
from src.mobile_review import candidate
for extra in ('','\nSynthetic isolation check.'):
    a=config(extra)
    assert a['artifactPlan']==dict(recordingEnabled=False,loggingEnabled=False,transcriptPlan=dict(enabled=True))
    assert not a['model'].get('tools') and not a.get('serverMessages')
    assert a['maxDurationSeconds']==60
    for other in (settings(), BODY):
        assert other['assistant']['artifactPlan']==dict(recordingEnabled=False,loggingEnabled=False,transcriptPlan=dict(enabled=False))
print('PASS synthetic-only transcript, no audio recording, no actions, isolated mobile and original config')
