"""Retell support fingerprint test. List endpoint only, never creates a call."""
import datetime,http.client,json,ssl
from pathlib import Path
from src.key_prompt import ask_key
HOST='api.retellai.com'
PATH='/v3/list-calls'
UA='Fenmere-Retell-Diagnostic/1.0 (support ticket 3925)'
OUT=Path('runtime/retell-fingerprint-private.json')
key=ask_key('Retell private API key ? explicit User-Agent diagnostic')
headers_to_keep={'date','server','content-type','content-length','x-amzn-trace-id','x-amzn-requestid','x-request-id','connection'}
results=[]
def request(label,token=''):
    timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
    headers={'Content-Type':'application/json','User-Agent':UA}
    if token: headers['Authorization']='Bearer '+token
    conn=http.client.HTTPSConnection(HOST,timeout=12,context=ssl.create_default_context())
    try:
        conn.request('POST',PATH,body=b'{}',headers=headers)
        response=conn.getresponse()
        kept={k.lower():v[:250] for k,v in response.getheaders() if k.lower() in headers_to_keep}
        response.read(4096) # discard response; do not retain call data
        result={'label':label,'started_utc':timestamp,'status':response.status,'headers':kept}
        results.append(result)
        print(label,response.status,kept.get('content-type',''))
    finally:
        conn.close()
try:
    request('unauthenticated_control')
    request('authenticated',key)
finally:
    key=''
if len(results)==2:
    OUT.write_text(json.dumps({'user_agent':UA,'body':'{}','header_names':['Content-Type','User-Agent','Authorization (authenticated request only)'],'requests':results},indent=2))
    print('Diagnostics saved privately. No call started.')
