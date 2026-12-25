import json, os, re
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request, HTTPRedirectHandler
from reportlab.graphics.barcode.qr import QrCodeWidget
import struct, zlib

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def qr_png(qr,n):
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    side=(n+8)*12
    rows=[]
    for y in range(-4,n+4):
        pixels=bytes(0 if 0<=x<n and 0<=y<n and qr.isDark(y,x) else 255
                     for x in range(-4,n+4) for _ in range(12))
        rows.append((bytes(1)+pixels)*12)
    header=struct.pack('>IIBBBBB',side,side,8,0,0,0,0)
    return (bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',header)
            +chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b''))

def main(email=None):
    if email and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email):
        raise ValueError('Invalid guest email')
    client = build_opener(ProxyHandler({}), NoRedirect())
    base = 'http://127.0.0.1:8765'
    with client.open(base+'/health', timeout=4) as response:
        if json.load(response).get('mode') != 'FIXTURE':
            raise RuntimeError('Expected FIXTURE')
    key = Path(__file__).with_name('runtime').joinpath('desk.key').read_text().strip()
    request = Request(base+'/v1/invite', data=b'', headers={'X-Lab-Key':key})
    with client.open(request, timeout=5) as response:
        invitation = json.load(response)
        link = invitation['link']
    if not re.fullmatch(r'/guest#[A-Za-z0-9_-]{43}', link):
        raise RuntimeError('Invalid invitation')
    qr = QrCodeWidget('https://demo.gtmflow.co.uk/fenmere/'+link[6:]).qr
    qr.make()
    n = qr.getModuleCount()
    png = qr_png(qr,n)
    path = Path(os.environ['LOCALAPPDATA'])/'FenmereVoiceInvitation.png'
    if email:
        import hashlib, time, tempfile
        folder=Path(__file__).parent/'runtime'/'demo-guests'
        folder.mkdir(exist_ok=True)
        target=folder/hashlib.sha256(email.casefold().encode()).hexdigest()
        with tempfile.NamedTemporaryFile(mode='w',dir=folder,delete=False) as temp:
            json.dump(dict(invitation=invitation['invitation'],expires=time.time()+1800),temp)
        os.replace(temp.name,target)
        path=path.with_name('FenmereGuest.png')
    path.write_bytes(png)
    print('Private invitation valid for 30 minutes:', path)

if __name__ == '__main__':
    import sys
    if '--guest' in sys.argv:
        main(input('Exact guest email allowed by Cloudflare Access: ').strip().casefold())
    else:
        main()
