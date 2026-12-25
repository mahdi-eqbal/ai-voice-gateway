"""Run one temporary Retell review session against the local Gateway."""
from src.key_prompt import ask_key
import hashlib
import re
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
import httpx
import uvicorn
from src.retell_edge import PATH, build

BIN = Path("runtime/cloudflared.exe")
SHA256 = "d0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba"

def main():
    with BIN.open("rb") as binary:
        if hashlib.file_digest(binary, "sha256").hexdigest() != SHA256:
            raise SystemExit("Cloudflared checksum mismatch")
    agent = sys.argv[1]
    if not re.fullmatch(r"agent_[a-zA-Z0-9]+", agent):
        raise SystemExit("Invalid test agent ID")
    probe = "--probe" in sys.argv[2:]
    import secrets
    app = build(secrets.token_bytes(32), "agent_probe")
    print("Checking tunnel before requesting key...", flush=True)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        marker = secrets.token_hex(16)
        server = uvicorn.Server(uvicorn.Config(app, headers=[("x-lab-probe",marker)], lifespan="off", access_log=False,
                                                proxy_headers=False, log_level="warning"))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        deadline = time.monotonic() + 8
        while not server.started and worker.is_alive() and time.monotonic() < deadline:
            time.sleep(.05)
        if not server.started:
            raise SystemExit("Receiver unavailable")
        published = []
        diagnostics = []
        connected = threading.Event()
        proc = subprocess.Popen([str(BIN.resolve()),"tunnel","--no-autoupdate","--protocol","http2","--edge-ip-version","4",
            "--metrics","127.0.0.1:0","--url",f"http://127.0.0.1:{port}"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace")
        def collect():
            for line in proc.stdout:
                if "Registered tunnel connection" in line:
                    connected.set()
                    print("Cloudflare edge registered", flush=True)
                if "could not lookup srv" in line.lower():
                    print("DNS SRV lookup failed", flush=True)
                if re.search(r'\b(?:ERR|ERROR|WARN)\b',line,re.I):
                    diagnostics.append(re.sub(r"https?://\S+","[url]",line.strip())[:240])
                match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com\b", line)
                if match and not published:
                    published.append(match.group())
        threading.Thread(target=collect, daemon=True).start()
        try:
            verified = False
            ready_until = time.monotonic() + (40 if probe else 90)
            while proc.poll() is None and time.monotonic() < (app.end if verified else ready_until):
                if published and connected.is_set() and not verified:
                    try:
                        with httpx.Client(timeout=8,trust_env=False) as client:
                            base = published[0]
                            replies=[client.get(base+p) for p in (PATH,"/v1/queue")]
                            statuses=[r.status_code for r in replies]
                            verified = statuses == [404,404] and all(
                                r.headers.get("x-lab-probe")==marker for r in replies)
                            if not verified:
                                diagnostics.append(f"HTTPS verification statuses: {statuses}")
                    except httpx.HTTPError as error:
                        diagnostics.append(f"HTTPS verification transport: {type(error).__name__}")
                    if verified:
                        if probe:
                            print("HTTPS probe passed", flush=True)
                            return
                        print("HTTPS probe passed.", flush=True)
                        expiry = threading.Timer(max(0, app.end-time.monotonic()), proc.terminate)
                        expiry.daemon = True
                        expiry.start()
                        try:
                            key = ask_key('Retell Webhook key').encode()
                        finally:
                            expiry.cancel()
                        if proc.poll() is not None or time.monotonic() >= app.end:
                            raise SystemExit("Tunnel expired before activation")
                        app.app = build(key, agent).app
                        print("HTTPS verified. Review URL:", published[0]+PATH, flush=True)
                time.sleep(.5)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
            server.should_exit = True
            worker.join(timeout=5)
            print("Tunnel closed.", flush=True)
        if not verified:
            for item in diagnostics[-3:]:
                print(item)
            raise SystemExit("Quick Tunnel was not reachable")

if __name__ == "__main__":
    main()
