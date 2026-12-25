"""Package the minimal offline fixture checks. Run from outputs."""
from pathlib import Path
import hashlib
import json
import zipfile

root=Path(__file__).resolve().parents[1]
source=json.loads((root/'evidence/local-build.json').read_text())
files="""lab.py gateway.py voicemail.py commercial.py src/schema.sql src/voice.py src/dialogue.py src/phone_fixture.py fixtures/catalog.json
requirements.lock requirements-rtc.txt tests/rtc.py tests/isolated_inventory.py tests/clean_fixture.py
tests/portable_check.py runtime/dialog0.wav""".split()
for group in ('rtc','core'):
    files.append(f'evidence/{group}-win64-py312.lock')
    files.extend(p.relative_to(root).as_posix() for p in sorted(
        (root/f'runtime/{group}-isolated/wheels').glob('*.whl')))
out=root/'runtime'/('check-'+source['build']+'.zip')
manifest=dict(build=source['build'],files={})
with zipfile.ZipFile(out.with_suffix('.tmp'),'w',zipfile.ZIP_STORED) as z:
    for name in files:
        p=root/name
        if p.is_symlink() or not p.resolve().is_relative_to(root):
            raise ValueError(name)
        data=p.read_bytes()
        digest=hashlib.sha256(data).hexdigest()
        if name in source['files'] and digest!=source['files'][name]:
            raise ValueError(name)
        manifest['files'][name]=digest
        z.writestr(name,data)
    z.writestr('kit.json',json.dumps(manifest,indent=2))
    z.writestr('Check.cmd','@echo off\r\ncd /d "%~dp0" || exit /b 1\r\npy -3.12 -I -B tests\\portable_check.py\r\npause\r\n')
    z.writestr('README.txt','Windows x64 with Python 3.12 and pip. Extract to a short writable path. Run Check.cmd or python -I -B tests/portable_check.py. No existing project required. Uses temporary files, loopback and synthetic audio. Check Fenmere-check.json after completion. Internal use only. No release approval.')
out.with_suffix('.tmp').replace(out)
print(out.name,len(files),out.stat().st_size)
