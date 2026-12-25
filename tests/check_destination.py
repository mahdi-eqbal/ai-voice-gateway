"""Read a portable kit report without executing its contents or claiming host identity."""
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = ['integrity', 'rtc offline install', 'core offline install', 'inventory',
          'RTC and VAD', 'Gateway and PostgreSQL']
PLATFORM = 'Windows x64 Python 3.12'
CLEANUP = 'temporary workspace cleanup'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), 'duplicate fields')
    return result


def load(path):
    with path.open('rb') as f:
        data = f.read(16385)
    require(len(data) <= 16384, 'oversized report')
    return json.loads(data.decode('utf-8-sig'), object_pairs_hook=unique)


def assess(r, build, local):
    require(isinstance(r, dict), 'expected object')
    keys = {'build','python','utc','passed','scope','release','status'}
    require(r.get('status') in ('PASS','INCOMPLETE'), 'invalid status')
    if r['status'] == 'INCOMPLETE':
        keys.update(('stage','error'))
    require(set(r) == keys, 'unexpected or missing fields')
    require(r['build'] == build, 'different build')
    require(r['scope'] == 'isolated synthetic checks only' and r['release'] is False,
            'invalid scope')
    stamp = datetime.fromisoformat(r['utc'])
    require(stamp.utcoffset() == timedelta(0), 'expected UTC')
    require(stamp != datetime.fromisoformat(local['utc']), 'same timestamp as local rehearsal')
    require(re.fullmatch(r'\d+\.\d+\.\d+', r['python']), 'invalid Python version')
    if r.get('stage') != PLATFORM:
        require(r['python'].startswith('3.12.'), 'different Python runtime')
    n = len(r['passed'])
    require(r['passed'] == STAGES[:n], 'unexpected sequence')
    if r['status'] == 'PASS':
        require(n == len(STAGES), 'partial PASS')
    else:
        expected = STAGES[n] if n < len(STAGES) else CLEANUP
        require(r['stage'] == expected or (n == 0 and r['stage'] == PLATFORM), 'invalid stop point')
        require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,63}',r['error']), 'invalid error code')
    return dict(build=build, status=r['status'], completed=n, stopped_at=r.get('stage'),
                host_identity_verified=False, release=False)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python -I -B tests/check_destination.py Fenmere-check.json')
    try:
        local = load(ROOT/'runtime/kit-local-check.json')
        current = json.loads((ROOT/'evidence/local-build.json').read_text())['build']
        report = load(Path(sys.argv[1]))
        expected = local['build']
        if isinstance(report,dict) and report.get('build') == current and (
                ROOT/'runtime'/f'check-{current}.zip').is_file():
            expected = current
        result = assess(report,expected,local)
        result['matches_current_build'] = result['build']==current
    except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError):
        sys.exit('Rejected: check format, build, stage sequence and local rehearsal timestamp.')
    print(json.dumps(result))
    sys.exit(0 if result['status']=='PASS' else 2)
