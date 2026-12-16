from http.client import HTTPConnection
from pathlib import Path
import json
headers={'Origin':'http://127.0.0.1:8771','X-Practice':'1','Content-Type':'audio/wav'}
def check(method,path,code,body=None,h=None):
    c=HTTPConnection('127.0.0.1',8771,timeout=10)
    c.request(method,path,body,h or {})
    r=c.getresponse()
    assert r.status==code,(path,r.status)
    if path=='/':assert "connect-src 'none'" in r.getheader('Content-Security-Policy')
    r.read()
    c.close()
check('GET','/',200)
check('GET','/v1/queue',403)
check('POST','/practice',403,b'bad')
check('POST','/practice',403,b'bad',dict(headers,Origin='https://invalid.example'))
check('POST','/practice',413,bytes(256045),headers)
check('POST','/practice',409,b'bad',dict(headers,**{'X-Context':'bogus'}))
check('POST','/practice',422,b'bad',headers)
print('PASS static isolation, no queue, origin, cap, invalid context, corrupt media')
