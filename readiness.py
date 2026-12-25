"""Read-only local presentation checks. Print only check names and aggregate counts."""
import http.client
import json
from pathlib import Path
import lab
from receipt_audit import audit_all

def read(path,desk=False,status=200):
    conn=http.client.HTTPConnection('127.0.0.1',8765,timeout=5)
    try:
        headers={'X-Queue-View':'index'}
        if desk:
            headers['X-Lab-Key']=Path('runtime/desk.key').read_text().strip()
        conn.request('GET',path,headers=headers)
        response=conn.getresponse()
        if response.status!=status:
            raise ValueError('Unexpected HTTP status')
        return json.loads(response.read()) if status==200 else None
    finally:
        conn.close()

def verify():
    if read('/health')!={'mode':'FIXTURE','db':1}:
        raise ValueError('Unexpected mode')
    for route in ('dashboard','queue','deadlines'):
        read('/v1/'+route,status=403)
    print('PASS local fixture and anonymous access checks')
    data=read('/v1/dashboard',True)
    items=read('/v1/queue',True)
    if len(items)!=sum(data['statuses'].values()) or len({x['ticket'] for x in items})!=len(items):
        raise ValueError('Queue changed')
    active=[x for x in items if x.get('followup') is not None]
    if len(active)!=data['tasks']['assigned']+data['tasks']['unassigned']:
        raise ValueError('Task totals differ')
    print('PASS queue',len(items),'open',len(active))
    if not data['mailbox'] or data['mailbox']['stalled'] or data['mailbox']['overdue']:
        raise ValueError('Check mailbox')
    print('PASS mailbox deadlines, watcher active:',data['mailbox']['watching'])
    audit=audit_all()
    saved=sum(x.get('handoff',{}).get('state')=='received' for x in items)
    if not audit['passed'] or data['receipts']!=[saved,0] or saved!=audit['verified_hold']:
        raise ValueError('Receipt totals differ')
    print('PASS reconciled holds',saved,'orders and outbound items zero')
    for name in ('docs/Fenmere-brief.pdf','runtime/clip0.wav','runtime/dialog.npz','runtime/bank.npz'):
        if not Path(name).stat().st_size:
            raise ValueError('Missing material')
    print('PASS offline brief and local audio assets present')

if __name__=='__main__':
    try:
        verify()
    except Exception as error:
        print('STOP',type(error).__name__,str(error) if type(error)==ValueError else 'Check local services and files')
        raise SystemExit(2)
