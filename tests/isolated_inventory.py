"""Record or verify Windows wheel sets and isolated installs. No network calls."""
from pathlib import Path
import hashlib
from importlib.metadata import distributions
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def canonical(name):
    return re.sub('[-_.]+','-',name).lower()


def snapshot(group, lock):
    base = ROOT/'runtime'/f'{group}-isolated'
    pins = {canonical(k):v for k,v in re.findall(
        r'^([\w.-]+)==(\S+)', (ROOT/lock).read_text(), re.M)}
    installed = {canonical(p.name): p.version for p in distributions(path=[str(base/'lib')])}
    if not pins or not pins.items() <= installed.items():
        raise SystemExit(f'{group}: missing or mismatched pins {sorted(pins.items()-installed.items())}')
    rows = []
    seen = set()
    for wheel in sorted((base/'wheels').glob('*.whl')):
        name,version,_ = wheel.name.split('-',2)
        name = canonical(name)
        if name in seen or installed.get(name) != version:
            raise SystemExit(f'Unexpected wheel: {wheel.name}')
        seen.add(name)
        with wheel.open('rb') as stream:
            digest = hashlib.file_digest(stream,'sha256').hexdigest()
        rows.append(f'{name}=={version} --hash=sha256:{digest}')
    if seen != installed.keys():
        raise SystemExit(f'{group}: incomplete wheel directory')
    return '\n'.join(sorted(rows))+'\n', sorted(seen-pins.keys())


if __name__ == '__main__':
    if sys.argv[1:] not in ([],['--record']):
        sys.exit('Use --record once, then run with no arguments to verify')
    for group,lock in [('rtc','requirements-rtc.txt'),('core','requirements.lock')]:
        data,extra = snapshot(group,lock)
        file = ROOT/'evidence'/f'{group}-win64-py312.lock'
        if sys.argv[1:]:
            with file.open('x',encoding='ascii') as output:
                output.write(data)
        elif file.read_text(encoding='ascii') != data:
            sys.exit(f'{group}: changed wheel contents or versions')
        print(group,len(data.splitlines()),'wheels, additional dependencies:',extra)
