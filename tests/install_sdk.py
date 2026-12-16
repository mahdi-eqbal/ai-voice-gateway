import urllib.request as u,json,hashlib,base64,io,tarfile,pathlib
for name,v in [('retell-client-js-sdk','3.0.5'),('eventemitter3','5.0.1')]:
    dist=json.load(u.urlopen(f'https://registry.npmjs.org/{name}/{v}',timeout=15))['dist']
    assert dist['tarball']==f'https://registry.npmjs.org/{name}/-/{name}-{v}.tgz'
    raw=u.urlopen(dist['tarball'],timeout=20).read(2000000)
    assert 'sha512-'+base64.b64encode(hashlib.sha512(raw).digest()).decode()==dist['integrity']
    print(name,v,dist['integrity'])
    target=pathlib.Path('runtime/node_modules',name)
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for m in t:
            if not m.isfile(): continue
            path=target.joinpath(m.name.removeprefix('package/'))
            assert path.resolve().is_relative_to(target.resolve()) and m.size<1000000
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(t.extractfile(m).read())
