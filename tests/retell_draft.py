"""Offline preflight. Does not read the dashboard or call the vendor."""
import hashlib
import json
import re
import wave
from pathlib import Path


def products(text):
    return {sku: name for name, sku in re.findall(
        r'([a-z]+ [a-z]+) \(([A-Z][0-9]+)\)', text)}


if __name__ == '__main__':
    text = Path('fixtures/retell-rfq.txt').read_text(encoding='utf-8-sig').strip()
    catalog = json.loads(Path('fixtures/catalog.json').read_text())
    assert products(text) == catalog
    assert products(text.replace('F15', 'F51')) != catalog
    script = json.loads(Path('fixtures/dialog.json').read_text())[:4]
    assert [expected for _, expected in script] == ['product','quantity','F15 15','F15 50']
    seconds = []
    for i, (phrase, expected) in enumerate(script):
        with wave.open(f'runtime/dialog{i}.wav') as f:
            assert f.getparams()[:3] == (1, 2, 16000)
            seconds.append(round(f.getnframes()/16000, 3))
    assert 0 < sum(seconds) < 60
    result = dict(mode='FIXTURE offline preflight only', catalog=catalog,
                  prompt_sha256=hashlib.sha256(text.encode()).hexdigest(),
                  synthetic_input_seconds=seconds, cap_seconds=60,
                  remote_call_executed=False)
    print(result)
    Path('evidence/retell-preflight.json').write_text(json.dumps(result, indent=2))

