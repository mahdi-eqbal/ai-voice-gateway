"""Offline diagnostics. No Gateway startup, database connection or package installation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_check import fingerprint

dialog = """
import sys
sys.path.insert(0,'.')
from src.dialogue import advance
state={}
for words in ('filter fifteen','fifteen each','change quantity to fifty each','yes'):
    slots,phase,_=advance(state,words)
    state=dict(slots=slots,phase=phase)
if phase!='review' or slots!=dict(sku='F15',quantity=50,unit='each'): raise RuntimeError()
if advance(state,'','catalog_unverified')[:2]!=({},'callback'): raise RuntimeError()
if advance(state,'cancel')[:2]!=({},'cancelled'): raise RuntimeError()
"""


def probe(code, cwd=ROOT, isolated=True):
    flags = ['-I','-B'] + (['-S'] if isolated else [])
    try:
        p = subprocess.run([sys.executable,*flags,'-c',code],cwd=cwd,timeout=20,
                           stdin=subprocess.DEVNULL,capture_output=True)
    except subprocess.TimeoutExpired:
        return 'timeout'
    if not p.returncode:
        return 'pass'
    return next((name for name in ('PermissionError','ModuleNotFoundError','ImportError','OSError')
                 if name.encode()+b':' in p.stderr),'failed')


def main():
    current=fingerprint()
    if current!=json.loads((ROOT/'evidence/local-build.json').read_text()):
        sys.exit('Source drift. Review before running.')
    inputs=['fixtures/catalog.json','src/voice.py','src/dialogue.py']
    with tempfile.TemporaryDirectory() as temp:
        for name in inputs:
            dest=Path(temp)/name
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes((ROOT/name).read_bytes())
        checks={'standalone_dialogue':probe(dialog,temp)}
    setup="import sys; sys.path.insert(0,'.'); import lab; "
    checks['gateway_imports']=probe(setup+"from fastapi import FastAPI; from psycopg import connect; from uvicorn import Config",isolated=False)
    voice="import sys; sys.path[:0]=['runtime/voice-deps','.','.deps']; "
    checks['voice_imports']=probe(voice+"from pocketsphinx import Decoder; from espeakng_loader import load_library; import numpy",isolated=False)
    rtc="import sys; sys.path.insert(0,'runtime/rtc-isolated/lib'); "
    for key,stmt in [('rtc','from aiortc import RTCPeerConnection; from av import AudioFrame'),
                     ('vad','from webrtcvad import Vad')]:
        checks[key]=probe(rtc+stmt)
    archives={}
    for path in (ROOT/'runtime').glob('handoff-fenmere-*.zip'):
        try:
            with zipfile.ZipFile(path) as z:
                changed=[name for name,digest in current['files'].items()
                         if 'outputs/'+name not in z.namelist() or
                         hashlib.sha256(z.read('outputs/'+name)).hexdigest()!=digest]
                archives[path.name]=dict(different_sources=changed)
        except (OSError,zipfile.BadZipFile,RuntimeError):
            archives[path.name]='unreadable'
    report=dict(build=current['build'],python=sys.version.split()[0],checks=checks,
                local_archives=archives,clean_host_verified=False)
    print(json.dumps(report,indent=2))
    if any(v!='pass' for v in checks.values()):
        sys.exit(1)


if __name__=='__main__':
    main()
