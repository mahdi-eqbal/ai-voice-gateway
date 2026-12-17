"""Run one temporary Retell review session against the local Gateway."""
import getpass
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
    key = b"synthetic-connectivity-probe-only" if probe else getpass.getpass("Paste Webhook key (hidden): ").strip().encode()
    app = build(key, agent)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, lifespan="off", access_log=False,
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
        proc = subprocess.Popen([str(BIN.resolve()),"tunnel","--no-autoupdate","--protocol","http2",
            "--metrics","127.0.0.1:0","--url",f"http://127.0.0.1:{port}"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace")
        def collect():
            for line in proc.stdout:
                if " ERR " in line:
                    diagnostics.append(re.sub(r"https?://\S+","[url]",line.strip())[:240])
                match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com\b", line)
                if match and not published:
                    published.append(match.group())
        threading.Thread(target=collect, daemon=True).start()
        try:
            verified = False
            ready_until = time.monotonic() + 55
            while proc.poll() is None and time.monotonic() < (app.end if verified else ready_until):
                if published and not verified:
                    try:
                        with httpx.Client(timeout=3,trust_env=False) as client:
                            base = published[0]
                            verified = all(client.get(base+p).status_code == 404 for p in (PATH,"/v1/queue"))
                    except httpx.HTTPError:
                        pass
                    if verified:
                        print("HTTPS verified. Review URL:", published[0]+PATH, flush=True)
                        if probe:
                            return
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
