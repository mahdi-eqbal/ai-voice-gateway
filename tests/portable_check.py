"""Run the local diagnostic kit only, in a fresh temporary workspace."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

root = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((root/'kit.json').read_text(encoding='utf8'))
    result = dict(build=manifest['build'], python=sys.version.split()[0],
                  utc=datetime.now(timezone.utc).isoformat(), passed=[],
                  scope='isolated synthetic checks only', release=False)
    stage = 'Windows x64 Python 3.12'
    try:
        if sys.platform!='win32' or sys.version_info[:2]!=(3,12) or sys.maxsize<=2**32:
            raise RuntimeError(stage)
        stage = 'integrity'
        with tempfile.TemporaryDirectory(prefix='fm-') as tmp:
            work = Path(tmp)
            for name,digest in manifest['files'].items():
                dest = work/name
                if not dest.resolve().is_relative_to(work.resolve()):
                    raise ValueError(name)
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(root/name,dest)
                with dest.open('rb') as stream:
                    if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:
                        raise ValueError(name)
            result['passed'].append(stage)
            def run(label,*args):
                nonlocal stage
                stage=label
                print('Checking',label,flush=True)
                subprocess.run([sys.executable,'-I','-B',*args],cwd=work,check=True)
                result['passed'].append(label)
            for group in ('rtc','core'):
                base = f'runtime/{group}-isolated'
                run(group+' offline install','-m','pip','--isolated','--disable-pip-version-check',
                    'install','-q','--no-index','--no-cache-dir','--no-compile','--require-hashes',
                    '--only-binary=:all:','--find-links',base+'/wheels','--target',base+'/lib',
                    '-r',f'evidence/{group}-win64-py312.lock')
            run('inventory','-S','tests/isolated_inventory.py')
            run('RTC and VAD','-S','tests/rtc.py','--isolated')
            run('Gateway and PostgreSQL','-S','tests/clean_fixture.py')
            stage='temporary workspace cleanup'
        result['status']='PASS'
    except Exception as exc:
        result.update(status='INCOMPLETE',stage=stage,error=type(exc).__name__)
    out=root/'Fenmere-check.json'
    out.write_text(json.dumps(result,indent=2),encoding='utf8')
    print(result['status'],result.get('stage',''),out.name)
    return 0 if result['status']=='PASS' else 1


if __name__=='__main__':
    sys.exit(main())
