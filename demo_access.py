"""Local project grants, checked on every authenticated request."""
import hashlib
import json
import re
import time
from pathlib import Path
from guest_edge import STATIC

ROOT=Path(__file__).parent/'runtime'

def permitted(email,path,tokens):
    if not isinstance(email,str) or not email:
        return False
    if email==(ROOT/'demo-owner.txt').read_text().strip().casefold():
        return True
    if not path.startswith('fenmere/'):
        return False
    grant=ROOT/'demo-guests'/hashlib.sha256(email.encode()).hexdigest()
    if not grant.is_file():
        return False
    record=json.loads(grant.read_text())
    if record['expires']<=time.time():
        return False
    route='/'+path[8:]
    if route=='/' or route in STATIC or re.fullmatch('/guest/sample/[01235]',route):
        return True
    return (route in ('/guest/request','/guest/voice') and len(tokens)==1
            and hashlib.sha256(tokens[0].encode()).hexdigest()==record['invitation'])
