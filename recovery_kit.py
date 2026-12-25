"""Build an operator-only recovery kit from a positive list, with a clean restore."""
from pathlib import Path
import hashlib, json, zipfile, tempfile, subprocess, sys, os, shutil
root=Path(__file__).resolve().parent
os.chdir(root)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
dest=root.parent/'Fenmere-Recovery'
dest.mkdir(exist_ok=True)
files={}
for pattern in ('*.py','*.cmd','*.ps1','requirements*.txt','requirements.lock','src/*.py','src/*.js','src/*.css','src/*.html','src/*.sql','fixtures/*.json','fixtures/*.txt','docs/RECOVERY_SHOW_FA.md','docs/PRIVATE_START_FA.md','docs/DEPENDENCY_REVIEW_FA.md','tests/showcase.template.html','runtime/core-isolated/patched/certifi/cacert.pem','docs/*.pdf','docs/*.html','tests/*.py','tests/*.cjs','tests/*.html','evidence/core-win64-py312.lock','runtime/core-isolated/patched/**/*','runtime/voice-deps/**/*','runtime/pg16/pgserver/pginstall/**/*','runtime/portal-wheels/*.whl','runtime/cloudflared.exe','runtime/*.npz','runtime/clip[0-9].wav','runtime/dialog[0-6].wav','runtime/unverified-test.wav','runtime/voice-preview.zip','runtime/voice-preview/*'):
    for p in root.glob(pattern):
        if p.is_junction() or not p.is_file() or '__pycache__' in p.parts or p.suffix.lower() in ('.pyc','.key','.dpapi','.pfx'):continue
        if any(q.is_symlink() or q.is_junction() for q in (p,*(root/a for a in p.relative_to(root).parents)) if q!=Path('.')):raise ValueError(p)
        files[p.relative_to(root).as_posix()]=sha(p)
stamp=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()[:12]
archive=dest/f'Fenmere-{stamp}.zip'
with zipfile.ZipFile(archive.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for name in sorted(files):z.write(name,name)
    z.writestr('SHA256.json',json.dumps(files,sort_keys=True,indent=2))
with tempfile.TemporaryDirectory(prefix='fenmere-restore-') as tmp:
    with zipfile.ZipFile(archive.with_suffix('.tmp')) as z:z.extractall(tmp)
    base=Path(tmp)
    for name,digest in files.items():
        if sha(base/name)!=digest:raise ValueError(name)
    subprocess.run([sys.executable,'-I','-S','-B','tests/showcase.py'],cwd=tmp,check=True,timeout=20)
    assert sha(base/'runtime/voice-preview.zip')==files['runtime/voice-preview.zip']
    for test in ('tests/clean_fixture.py','tests/demo_access_local.py'):
        subprocess.run([sys.executable,'-I','-S','-B','-c',"import sys,runpy;sys.path[:0]=['runtime/core-isolated/patched','.'];runpy.run_path("+repr(test)+",run_name='__main__')"],cwd=tmp,check=True,timeout=100)
archive.with_suffix('.tmp').replace(archive)
archive.with_suffix('.sha256').write_text(sha(archive)+'  '+archive.name+'\n')
print(archive,len(files),archive.stat().st_size)
