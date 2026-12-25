"""Identify a local source snapshot independently of Git. Never traverse private lab data."""
import hashlib,json,re,sys
from pathlib import Path
from importlib.metadata import distributions
ROOT=Path(__file__).resolve().parent
manifest=ROOT/'evidence'/'local-build.json'
patterns=('*.py','*.ps1','*.cmd','requirements*.txt','requirements.lock','src/*.py','src/*.js',
          'src/*.html','src/*.css','src/*.sql','fixtures/*.json','fixtures/*.txt','docs/Acceptance.html')
def fingerprint():
    files={}
    for pattern in patterns:
        for p in ROOT.glob(pattern):
            if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(ROOT):continue
            files[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    stamp=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()[:16]
    return dict(build='fenmere-'+stamp,files=files)
def inventory():
    def norm(s):return re.sub('[-_.]+','-',s.lower())
    def read_pins(file):
        return {norm(k):v for k,v in re.findall(r'^([\w.-]+)==([^\s]+)',(ROOT/file).read_text(),re.M)}
    pins=read_pins('requirements.lock')
    rtc_pins=read_pins('requirements-rtc.txt')
    result=[]
    for folder in ('.deps','runtime/voice-deps','runtime/p02-deps','runtime/monitor-deps','runtime/retell-desktop-deps','runtime/pg16','runtime/rtc-deps','bundled-python'):
        rtc=folder=='runtime/rtc-deps'
        active_pins=rtc_pins if rtc else pins
        path=Path(sys.base_prefix)/'Lib/site-packages' if folder=='bundled-python' else ROOT/folder
        for pkg in distributions(path=[str(path)]):
            meta=pkg.metadata
            if not meta.get('Name'):
                info=Path(pkg._path).name.removesuffix('.dist-info')
                name,_,ver=info.rpartition('-')
                if name and folder!='bundled-python':
                    result.append(dict(folder=folder,name=norm(name),installed=None,folder_version=ver,
                                       lock=active_pins.get(norm(name)),license_metadata=None))
                continue
            name=norm(meta['Name'])
            if folder=='bundled-python' and name not in pins:continue
            license=meta.get('License-Expression') or meta.get('License') or next(
                (v.split(' :: ')[-1] for v in meta.get_all('Classifier',[]) if v.startswith('License :: ')),None)
            if license and (len(license)>90 or '\n' in license):license='See package licence file'
            result.append(dict(folder=folder,name=name,installed=pkg.version,lock=active_pins.get(name),license_metadata=license))
    return dict(scope='Local Python folders only. Metadata, not licence clearance or vulnerability assessment.',
                packages=sorted(result,key=lambda x:(x['folder'],x['name'])),
                unverified_rtc_pins=sorted(set(rtc_pins)-{r['name'] for r in result if r['folder']=='runtime/rtc-deps' and r['installed']==r['lock']}),
                unverified_core_pins=sorted(set(pins)-{r['name'] for r in result if r['folder']!='runtime/rtc-deps' and r['installed']==r['lock']}))
if __name__=='__main__':
    current=fingerprint()
    print(current['build'],len(current['files']),'source files')
    if sys.argv[1:]==['--record']:
        deps=inventory()
        print('package records',len(deps['packages']),'unverified core pins',deps['unverified_core_pins'])
        for path,data in [(manifest,current),(ROOT/'evidence'/'local-dependencies.json',deps)]:
            temp=path.with_suffix('.tmp')
            temp.write_text(json.dumps(data,indent=2,sort_keys=True),encoding='utf8')
            temp.replace(path)
    elif not sys.argv[1:]:
        baseline=json.loads(manifest.read_text())
        if baseline!=current:
            for key in sorted(set(current['files'])|set(baseline['files'])):
                if current['files'].get(key)!=baseline['files'].get(key):print('changed',key)
            sys.exit(2)
    else:raise SystemExit('Use no arguments to verify or --record for a reviewed checkpoint')
