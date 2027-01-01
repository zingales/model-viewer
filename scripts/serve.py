"""Show a library over your own Tailscale network, with comments.
    python serve.py library.json start [--port 8420] [--allow someone@example.com] [--local]
    python serve.py library.json status | stop | problems      problems = what went wrong while people were viewing
Only the Tailscale account that owns this computer gets in, plus any --allow. Listens on this computer only; Tailscale passes requests on.
Nothing is on the public internet. Everything ends with "stop"."""
import base64, hashlib, json, os, re, secrets, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import comments
HERE = Path(__file__).resolve().parent
PART = 1 << 20      # models are sent in parts of this size

def code(): return hashlib.sha256(b"".join((HERE / f).read_bytes() for f in ("serve.py", "comments.py", "safe.py"))).hexdigest()[:16]      # so "start" can tell that a running server is out of date

def site(lib):
    d = Path(tempfile.gettempdir()) / "model_viewer_cache" / ("site_" + hashlib.sha256(str(Path(lib).resolve()).encode()).hexdigest()[:12])
    d.mkdir(parents=True, exist_ok=True); return d

def tailscale():
    c = [shutil.which("tailscale"), r"C:\Program Files\Tailscale\tailscale.exe", "/mnt/c/Program Files/Tailscale/tailscale.exe", "/Applications/Tailscale.app/Contents/MacOS/Tailscale"]
    return next((x for x in c if x and Path(x).exists()), None)

def me():
    exe = tailscale()
    if not exe: raise SystemExit("Tailscale not found. Use --local to view on this computer only.")
    j = json.loads(subprocess.run([exe, "status", "--json"], capture_output=True, check=True).stdout.decode("utf-8", "replace"))
    if j["BackendState"] != "Running": raise SystemExit("Tailscale is not connected.")
    return exe, j["Self"]["DNSName"].rstrip("."), j["User"][str(j["Self"]["UserID"])]["LoginName"]

def shared(exe):
    """ports that Tailscale is sharing now, by this page or by anyone else on this computer"""
    try: j = json.loads(subprocess.run([exe, "serve", "status", "--json"], stdin=subprocess.DEVNULL, capture_output=True, timeout=20).stdout.decode("utf-8", "replace"))
    except (OSError, ValueError, subprocess.SubprocessError): return set()
    return {int(p) for c in [j, *(j.get("Foreground") or {}).values()] for p in (c.get("TCP") or {})}

class Refused(Exception): pass

def listening(lib):
    """is a chat waiting for comments right now? comments.py renews this mark while it waits"""
    try: return time.time() - (site(lib) / "listening").stat().st_mtime < 10
    except OSError: return False

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"; timeout = 60
    def log_message(self, *a): pass
    def note(self, text):
        """one line in problems.log, for "serve.py library.json problems" """
        f = self.server.site / "problems.log"
        if f.exists() and f.stat().st_size > 1e6: f.replace(f.with_suffix(".old"))
        line = re.sub(r"[^\x20-\x7e]+", " ", f"{datetime.now():%m-%d %H:%M:%S} {self.who() or 'refused'}: {text}")[:600]
        with f.open("a", encoding="utf-8") as o: o.write(line + "\n")
    def send(self, code, body, kind="application/json", cache="no-store"):
        body = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("X-Frame-Options", "DENY"); 
        t, i = time.time(), 0
        try:
            self.end_headers()
            for i in range(0, len(body), 1 << 18): self.wfile.write(body[i:i + (1 << 18)])   # the 60 s limit is per write, so in pieces a slow connection can finish a big file
        except OSError as e:
            self.close_connection = True; self.note(f"sending {self.path[:80]} stopped at {i / 1e6:.1f} of {len(body) / 1e6:.1f} MB after {time.time() - t:.0f} s: {type(e).__name__} {e}")
    def who(self):
        """login of the visitor, or None to refuse. Tailscale adds these headers itself and drops any that a visitor sends."""
        s = self.server; host = (self.headers.get("Host") or "").lower(); forwarded = any(k.lower().startswith(("x-forwarded", "tailscale-")) for k in self.headers)
        if not forwarded: return "this computer" if host in (f"127.0.0.1:{s.server_port}", f"localhost:{s.server_port}") else None
        login = self.headers.get("Tailscale-User-Login", "")
        return login if s.name and host == f"{s.name}:{s.server_port}" and login in s.allow else None
    def do_GET(self):
        s = self.server
        if not self.who(): self.note(f"not allowed: {self.headers.get('Tailscale-User-Login', 'no login')} asked for {self.path[:80]}"); return self.send(403, "Not allowed", "text/plain")
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"): return self.send(200, (s.site / "index.html").read_bytes(), "text/html; charset=utf-8")
        if m := re.fullmatch(r"/index_files/([0-9a-f]{24}\.js)", path):
            f = s.site / "index_files" / m[1]
            if f.exists(): return self.send(200, f.read_bytes(), "text/javascript", "private, max-age=31536000, immutable")
        if m := re.fullmatch(r"/index_files/([0-9a-f]{24})/(\d{1,5})", path):
            f = s.site / "index_files" / f"{m[1]}.bin"
            if f.exists():
                with f.open("rb") as o: o.seek(int(m[2]) * PART); b = o.read(PART)
                if b: return self.send(200, b, "application/octet-stream", "private, max-age=31536000, immutable")
        if path.startswith("/index_files/"): self.note(f"asked for {path[:80]}, which is not there")
        if path == "/api/comments": return self.state()
        if path == "/api/sharing" and self.who() == "this computer": return self.send(200, dict(own=bool(s.ts and s.ts.poll() is None)))
        self.send(404, "Not found", "text/plain")
    def state(self):
        s = self.server
        try: now = json.loads((s.site / "versions.json").read_text(encoding="utf-8"))      # which versions the newest build has, so an open page can name what is new
        except (OSError, ValueError): now = []
        self.send(200, dict(comments=comments.public(comments.load(s.lib)["comments"]), listening=listening(s.lib), build=(s.site / "build.txt").read_text(), versions=now))
    def do_POST(self):
        s = self.server; who = self.who(); n = int(self.headers.get("Content-Length") or 0); self.close_connection = True
        # the extra header can't be sent by another web page, so other sites can't post here through the user's browser
        if not who or self.headers.get("X-Viewer") != "1" or self.headers.get("Content-Type") != "application/json": return self.send(403, "Not allowed", "text/plain")
        if n > 12e6: return self.send(413, "Too large", "text/plain")
        try:
            b = json.loads(self.rfile.read(n)); do = self.path
            if do == "/api/stop":
                if who != "this computer" or not secrets.compare_digest(str(b.get("token")), s.token): return self.send(403, "Not allowed", "text/plain")
                self.send(200, {}); threading.Thread(target=s.shutdown).start(); return
            if do == "/api/problem":
                ua = self.headers.get("User-Agent") or ""; dev = " ".join(next((k for k in ks if k in ua), "") for ks in (("iPhone", "iPad", "Android", "Macintosh", "Windows", "Linux"), ("Edg", "Firefox", "Chrome", "Safari")))
                for x in b["lines"][:60]: self.note(f"{dev}: {str(x)[:400]}")
                return self.send(200, {})
            if do == "/api/add":
                L = json.loads(s.lib.read_text(encoding="utf-8-sig")); m = next(m for m in L["models"] if m["name"] == b["model"]); next(v for v in m["versions"] if v["name"] == b["version"])
                num = lambda a: [float(x) for x in a]; c = dict(model=b["model"], version=b["version"], text=str(b["text"]).strip()[:4000], point=num(b["point"])[:3], normal=num(b["normal"])[:3], radius=float(b["radius"]), view=b["view"])
                if not c["text"] or len(c["point"]) != 3 or len(json.dumps(c["view"])) > 4000: raise ValueError
                img = str(b.get("image", "")); jpg = base64.b64decode(img.split(",", 1)[1]) if img.startswith("data:image/jpeg;base64,") else b""
                def add(d):
                    c.update(id=d["next"], status="sent", by=who, made=datetime.now().isoformat(timespec="seconds"), saved=time.time()); d["next"] += 1; d["comments"].append(c)
                    if jpg[:3] == b"\xff\xd8\xff": p = s.lib.parent / "comments"; p.mkdir(exist_ok=True); (p / f"{c['id']}.jpg").write_bytes(jpg)
                comments.change(s.lib, add)
            elif do == "/api/delete":
                i = int(b["id"])
                def drop(d):
                    if comments.find(d, i).get("kind") == "pin": raise Refused("Pins from Claude can be resolved, not deleted.")
                    d["comments"] = [c for c in d["comments"] if c["id"] != i]
                comments.change(s.lib, drop); (s.lib.parent / "comments" / f"{i}.jpg").unlink(missing_ok=True)
            elif do in ("/api/edit", "/api/answer"):
                text = str(b["text"]).strip()[:4000]
                if not text: raise ValueError
                def put(d):
                    c = comments.find(d, int(b["id"])); pin = c.get("kind") == "pin"
                    if pin != (do == "/api/answer"): raise ValueError
                    if c["status"] not in (("open", "answered") if pin else ("sent",)): raise Refused("Claude has already read this, so it can't be changed. Carry on in the chat.")
                    if pin: c.update(answer=text, answer_by=who, status="answered")
                    else: c["text"] = text
                    c["saved"] = time.time()
                comments.change(s.lib, put)
            elif do == "/api/resolve":
                comments.change(s.lib, lambda d: comments.resolve(comments.find(d, int(b["id"])), str(b.get("outcome") or "").strip()[:400], who, True))
            elif do == "/api/reopen":
                comments.change(s.lib, lambda d: comments.reopen(comments.find(d, int(b["id"]))))
            else: return self.send(404, "Not found", "text/plain")
        except Refused as e: return self.send(409, str(e), "text/plain; charset=utf-8")
        except (KeyError, ValueError, TypeError, StopIteration, AttributeError): return self.send(400, "That comment could not be read", "text/plain")
        self.state()

def run(lib, port, allow, local):
    d = site(lib); exe, name, login = (None, None, None) if local else me()
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler); s.daemon_threads = True
    s.lib, s.site, s.name, s.allow, s.token = Path(lib).resolve(), d, name and name.lower(), {login, *allow} - {None}, secrets.token_hex(16)
    ts = s.ts = None
    if not local:
        ts = s.ts = subprocess.Popen([exe, "serve", f"--http={port}", f"http://127.0.0.1:{port}"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=(d / "tailscale.log").open("w"))   # runs only while we do
        time.sleep(2)
        if ts.poll() is not None: raise SystemExit("Tailscale would not share the page: " + (d / "tailscale.log").read_text()[-500:])
    url = f"http://127.0.0.1:{port}/" if local else f"http://{name}:{port}/"
    (d / "server.json").write_text(json.dumps(dict(pid=os.getpid(), port=port, url=url, token=s.token, code=code(), allow=sorted(s.allow)))); 
    signal.signal(signal.SIGTERM, lambda *a: threading.Thread(target=s.shutdown).start())
    try: s.serve_forever()
    finally:
        if ts and exe.startswith("/mnt/"):         # from WSL, ending our side leaves the Windows program running, so end exactly that one
            subprocess.run(["/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='tailscale.exe'\" | "
                            f"Where-Object {{$_.CommandLine -match '--http={port} http://127.0.0.1:{port}$'}} | ForEach-Object {{Stop-Process -Id $_.ProcessId}}"], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        if ts: ts.terminate()
        (d / "server.json").unlink(missing_ok=True)

def running(d):
    try:
        j = json.loads((d / "server.json").read_text()); urllib.request.urlopen(f"http://127.0.0.1:{j['port']}/api/comments", timeout=5).read(); return j
    except (OSError, ValueError): return None

def taken(j):
    """is the page's Tailscale port held by a program that the page did not start? Then a restart could not get the same link back"""
    exe = tailscale()
    if not exe or "//127.0.0.1" in j["url"] or j["port"] not in shared(exe): return False
    try: return not json.loads(urllib.request.urlopen(f"http://127.0.0.1:{j['port']}/api/sharing", timeout=5).read())["own"]
    except (OSError, ValueError, KeyError): return False       # a server from before this check

def trouble(j, tries=1):
    """why the address the user was given does not answer, or None if it does. The Tailscale side is a process of its own and can end by itself"""
    url = j["url"] + "api/comments"; exe = tailscale() or ""
    for i in range(tries):
        if i: time.sleep(1)
        try:
            if exe.startswith("/mnt/") and "//127.0.0.1" not in url:       # WSL may not know Tailscale names, Windows does
                r = subprocess.run(["/mnt/c/Windows/System32/curl.exe", "-sS", "--noproxy", "*", "-m", "8", "-o", "NUL", "-w", "%{http_code}", url], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20)
                if r.stdout.strip() == "200": return None
                why = r.stderr.strip() or f"it answered {r.stdout.strip()}"
            else: urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=8).read(); return None
        except (OSError, ValueError, subprocess.SubprocessError) as e: why = str(getattr(e, "reason", e))
    return why

def main():
    a = sys.argv[1:]; allow = []; port = 8420; local = "--local" in a; a = [x for x in a if x != "--local"]
    while "--allow" in a: i = a.index("--allow"); allow.append(a[i + 1]); del a[i:i + 2]
    if "--port" in a: i = a.index("--port"); port = int(a[i + 1]); del a[i:i + 2]
    if len(a) != 2 or a[1] not in ("start", "stop", "status", "problems", "run"): raise SystemExit(__doc__)
    lib, do = Path(a[0]).resolve(), a[1]; d = site(lib); j = running(d)
    if do == "run": return run(lib, port, allow, local)
    if do == "problems":
        f = d / "problems.log"; return print("\n".join(f.read_text(encoding="utf-8").splitlines()[-60:]) if f.exists() else "none recorded")
    if do == "status":
        if not j: return print("not running")
        if why := trouble(j, 2): raise SystemExit(f"NOT WORKING: the page runs on this computer, but {j['url']} does not answer, so other devices can't open it ({why}). Repair it with: serve.py library.json start")
        return print(f"running at {j['url']} for {', '.join(j['allow']) or 'this computer only'} (tested: that address answers)")
    def stop():
        r = urllib.request.Request(f"http://127.0.0.1:{j['port']}/api/stop", json.dumps(dict(token=j["token"])).encode(), {"X-Viewer": "1", "Content-Type": "application/json"}); urllib.request.urlopen(r, timeout=10).read()
        for _ in range(300):
            if not (d / "server.json").exists(): break
            time.sleep(.1)
    if do == "stop":
        if not j: return print("not running")
        stop(); return print("stopped")
    subprocess.run([sys.executable, "-B", str(HERE / "build_viewer.py"), str(lib), "--site"]).returncode and sys.exit("The build stopped (see above)" + (", so the page keeps showing the last good build." if j else "."))
    why = j and trouble(j, 2)
    if j and not why and j.get("code") == code(): return print(f"already running at {j['url']}, now with the new build")
    if j and taken(j):
        raise SystemExit(f"NOT RESTARTED: another program is sharing port {j['port']} through Tailscale, so a restart would lose {j['url']}. The page was left running with the new build, "
                         + (f"but that address does not answer ({why})" if why else "and that address answers, but its scripts are the old ones")
                         + f". Find who started 'tailscale serve --http={j['port']}', have them end it, then run start again.")
    if j:                                          # its scripts changed, or its address stopped answering: same link, same people, new server
        print(f"restarting the server, because {'its address does not answer: ' + why if why else 'its scripts were updated'}"); port = j["port"]; local = "//127.0.0.1" in j["url"]; allow = sorted({*allow, *j["allow"]}); stop()
    import socket
    exe = None if local else tailscale(); first = port; held = shared(exe) if exe else set()
    for _ in range(10):                            # after a stop, Tailscale needs a moment to let go
        if not (j and port in held): break
        time.sleep(1); held = shared(exe)
    for port in range(port, port + 20):
        with socket.socket() as k:
            if port not in held and k.connect_ex(("127.0.0.1", port)): break
    if port != first: print(f"NOTE: port {first} is in use by {'another program sharing through Tailscale' if first in held else 'another program'}, so the link is different: port {port}")
    log = (d / "server.log").open("w"); opt = dict(creationflags=0x00000008 | 0x00000200 | 0x01000000) if os.name == "nt" else dict(start_new_session=True)
    cmd = [sys.executable, "-B", str(HERE / "serve.py"), str(lib), "run", "--port", str(port), *(["--local"] if local else []), *sum((["--allow", x] for x in allow), [])]
    try: p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, **opt)
    except PermissionError: opt["creationflags"] &= ~0x01000000; p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, **opt)
    for _ in range(60):
        time.sleep(.5); j = running(d)
        if j:
            if why := trouble(j, 15): raise SystemExit(f"NOT WORKING: the page runs on this computer, but {j['url']} does not answer ({why}). Is Tailscale connected?")
            return print(f"running at {j['url']}\nopen to: {', '.join(j['allow']) or 'this computer only'}")
        if p.poll() is not None: break
    raise SystemExit("did not start: " + (d / "server.log").read_text()[-800:])
if __name__ == "__main__": main()
