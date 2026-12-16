from src.retell_web import create_session, SecretStr
import httpx,json
key=SecretStr('fake-only')
try:
    create_session('sandbox',key)
    raise AssertionError('live path enabled')
except PermissionError:
    pass
requests=[]
for code,body in [(201,{'call_id':'fixture','access_token':'temporary'}),(200,{'access_token':'bad'}),(200,{}),(302,{}),(401,{}),(429,{}),(503,{})]:
    def respond(req):
        requests.append(req)
        assert req.method=='POST' and str(req.url)=='https://api.retellai.com/v3/create-web-call'
        assert req.headers['Authorization']=='Bearer fake-only'
        assert json.loads(req.content)["agent_version"]=="latest_published"
        agent=json.loads(req.content)['agent_override']['agent']
        assert agent==dict(max_call_duration_ms=60000,data_storage_setting='basic_attributes_only')
        return httpx.Response(code,json=body,headers={'Location':'https://example.invalid/'})
    try:
        session=create_session('sandbox',key,transport=httpx.MockTransport(respond))
        assert code==201 and 'temporary' not in repr(session)
    except RuntimeError as err:
        assert code!=201 and str(err)=='web call unavailable'
assert len(requests)==7
print('FIXTURE Retell v3: live blocked, token masked, malformed response, redirect, 401, 429, 503 handled without retry')
