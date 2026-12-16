"""Offline audio check over Chrome USB forwarding. No access to Gateway routes."""
from pathlib import Path
import lab
import uvicorn
from fastapi import FastAPI,Request
from fastapi.responses import Response
app=FastAPI(openapi_url=None,docs_url=None,redoc_url=None)
assets={'/':('device.html','text/html'),'/desk.css':('desk.css','text/css'),'/device.js':('device.js','text/javascript')}
@app.middleware('http')
async def guard(req:Request,call):
    if req.headers.get('host') not in ('localhost:8771','127.0.0.1:8771') or req.method!='GET' or req.url.path not in assets:
        return Response(status_code=403)
    name,mime=assets[req.url.path]
    return Response((lab.ROOT/'src'/name).read_bytes(),media_type=mime,headers={
        'Content-Security-Policy':"default-src 'self'; connect-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        'Permissions-Policy':'microphone=(self), camera=(), geolocation=()',
        'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
if __name__=='__main__':
    uvicorn.run(app,host='127.0.0.1',port=8771,access_log=False,proxy_headers=False)
