"""Unbound private portal. Supply a trusted Access verifier before deployment."""
from fastapi import FastAPI, Request
from fastapi.responses import Response
from guest_edge import PROPOSED_HOST, catalogue

def build(verify_access=None, authorize=None):
    private=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    @private.api_route('/{path:path}',methods=['GET','POST'])
    async def guest(request:Request,path:str):
        headers=request.headers
        tokens=headers.getlist('cf-access-jwt-assertion')
        denied=Response(status_code=403,headers={'Cache-Control':'no-store'})
        if (headers.getlist('host')!=[PROPOSED_HOST] or len(tokens)!=1 or not tokens[0]
            or len(headers.getlist('origin'))>1 or not verify_access):
            return denied
        try:
            identity=await verify_access(tokens[0])
            if authorize is None:
                if identity is not True:
                    return denied
            elif not authorize(identity,path,headers.getlist('x-demo-token')):
                return denied
        except Exception:
            return denied
        if path=='portal-ready':
            return Response(status_code=404)
        return await catalogue(request,path,PROPOSED_HOST,'https://'+PROPOSED_HOST)
    return private

def access_verifier(team, audience, jwks, *, identity=False):
    """Use only the trusted Access JWKS supplied by the operator. No network I/O."""
    import re
    import jwt
    if not re.fullmatch('[a-z0-9][a-z0-9-]{0,62}',team) or not re.fullmatch('[a-f0-9]{64}',audience):
        raise ValueError('Missing Access configuration')
    issuer='https://'+team+'.cloudflareaccess.com'
    keys=jwt.PyJWKSet.from_dict(jwks)
    async def verify(token):
        if len(token)>16384:
            return False
        header=jwt.get_unverified_header(token)
        key=keys[header['kid']]
        if key.key_type!='RSA' or key.algorithm_name!='RS256':
            return False
        claims=jwt.decode(token,key.key,algorithms=['RS256'],issuer=issuer,audience=audience,
                          options={'require':['exp','iat','iss','aud','sub']})
        if claims.get('type')!='app' or not claims['sub']:
            return False
        return claims.get('email','').strip().casefold() if identity else True
    return verify


def configured_app():
    import os, json
    from pathlib import Path
    team = os.environ['FENMERE_ACCESS_TEAM']
    audience = os.environ['FENMERE_ACCESS_AUD']
    keys = json.loads(Path(os.environ['FENMERE_ACCESS_JWKS']).read_text(encoding='utf-8-sig'))
    from demo_access import permitted
    return build(access_verifier(team, audience, keys,identity=True),permitted)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(configured_app(), host='127.0.0.1', port=8773,
                proxy_headers=False, access_log=False, limit_concurrency=8)
