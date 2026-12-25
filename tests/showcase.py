from pathlib import Path
import base64,json,zipfile,wave,hashlib
root=Path(__file__).resolve().parents[1]
out=root/'runtime/voice-preview'
out.mkdir(exist_ok=True)
clips={}
for i,name in enumerate(['dialog0','dialog1','dialog2','dialog3','dialog5',None,'unverified-test']):
    if not name:continue
    p=root/'runtime'/(name+'.wav')
    with wave.open(str(p)) as w:
        if w.getparams()[:3]!=(1,2,16000) or not 0<w.getnframes()<160000:
            raise ValueError(name)
    clips[i]='data:audio/wav;base64,'+base64.b64encode(p.read_bytes()).decode()
page=(root/'tests/showcase.template.html').read_text(encoding='utf8').replace('__AUDIO__',json.dumps(clips))
(out/'Start.html').write_text(page,encoding='utf8')
(out/'Fenmere-brief.pdf').write_bytes((root/'docs/Fenmere-brief.pdf').read_bytes())
archive=out.with_suffix('.zip')
(out/'README.txt').write_text("""FENMERE  /  PRIVATE PREVIEW

Extract all files together. Open Start.html in Chrome or Edge.
Select How to present this demo for the three-minute walkthrough.
Use the audio controls or follow the written transcript with sound off.
Open Fenmere-brief.pdf for the sample results. No install or sign-in required.

The examples are simulations. No live call, order or email is sent.
The separate mobile demonstration requires a private invitation.
""",encoding='utf8')
names=('Start.html','Fenmere-brief.pdf','README.txt')
with zipfile.ZipFile(archive.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED) as z:
    for name in names:
        z.writestr(zipfile.ZipInfo(name),(out/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(archive.with_suffix('.tmp')) as z:
    if tuple(z.namelist())!=names or any(z.read(n)!=(out/n).read_bytes() for n in names):
        raise ValueError('Offline kit mismatch')
archive.with_suffix('.tmp').replace(archive)
out.with_suffix('.sha256').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
