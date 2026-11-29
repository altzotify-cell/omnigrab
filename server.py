#!/usr/bin/env python3
"""OmniGrab Studio - local web UI backend for yt-dlp / ffmpeg / gallery-dl. No pip deps."""
import importlib.util, http.server, socketserver, json, subprocess, threading, shutil, shlex, os, re, sys, time, uuid, urllib.request, webbrowser, signal
from pathlib import Path

PORT = int(os.environ.get("PORT", 8765))
ROOT = Path(__file__).parent
DL = Path(os.environ.get("OMNI_DIR", Path.home() / "Downloads" / "OmniGrab"))
def _m(mod, exe): return [sys.executable, "-m", mod] if importlib.util.find_spec(mod) else [exe]
YT, GD = _m("yt_dlp", "yt-dlp"), _m("gallery_dl", "gallery-dl")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
GROUP = {} if os.name == "nt" else {"start_new_session": True}  # own process group so cancel can kill ffmpeg too


def disp(a):  # show friendly program name instead of "python -m yt_dlp"
    return [a[2].replace("_", "-")] + a[3:] if a[1:2] == ["-m"] else a
JOBS, CACHE, LOCK, SLOCK = {}, {}, threading.Lock(), threading.Lock()
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def run(cmd, t=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=t, env=ENV)
        return r.returncode, r.stdout, r.stderr
    except Exception as e:
        return 1, "", str(e)


def ver(s):
    return tuple(int(x) for x in re.findall(r"\d+", s or ""))


def netopts(o):  # cookies / proxy flags, validated so a stray value (e.g. a folder path in the proxy box) fails loudly
    cb, cf, px = o.get("cookies_browser"), o.get("cookies_file"), (o.get("proxy") or "").strip()
    if px and (re.search(r"[\s\\]", px) or re.match(r"^[A-Za-z]:", px)):
        raise ValueError(f"The Proxy field doesn't look like a proxy ({px!r}). Use something like socks5://127.0.0.1:9050, or leave it empty.")
    c = []
    if cb: c += ["--cookies-from-browser", cb]
    if cf: c += ["--cookies", cf]
    if px: c += ["--proxy", px]
    return c


def status(force=False):
    with SLOCK:  # startup warm-up thread and the first browser request must not both do the slow checks
        c = CACHE.get("s")
        if c and not force and time.time() - c[0] < 600:
            return c[1]
        rc, v, _ = run(YT + ["--version"])
        latest = ""
        try:
            with urllib.request.urlopen("https://pypi.org/pypi/yt-dlp/json", timeout=5) as r:
                latest = json.load(r)["info"]["version"]
        except Exception:
            pass
        v = v.strip() if rc == 0 else ""
        s = {
            "ytdlp": v, "latest": latest,
            "outdated": bool(v and latest and ver(v) < ver(latest)),
            "ffmpeg": run(["ffmpeg", "-version"])[1].split("\n")[0] if shutil.which("ffmpeg") else "",
            "gallerydl": run(GD + ["--version"])[1].strip() if (importlib.util.find_spec("gallery_dl") or shutil.which("gallery-dl")) else "",
            "outdir": str(DL),
        }
        CACHE["s"] = (time.time(), s)
        return s


def update():
    rc, o, e = run(YT + ["-U"], 180)
    if rc != 0 or "pip" in (o + e).lower():  # pip-installed -> upgrade via pip (same packages as setup.bat)
        rc, o, e = run([sys.executable, "-m", "pip", "install", "-U", "--disable-pip-version-check", "yt-dlp[default]", "gallery-dl"], 180)
    return {"ok": rc == 0, "log": (o + e)[-800:], "status": status(True)}


def inspect(url, opts=None):
    rc, o, e = run(YT + netopts(opts or {}) + ["-J", "--flat-playlist", "--no-warnings", url], 90)
    i = None
    if rc == 0 and o.strip():
        try: i = json.loads(o)
        except ValueError: pass
    if not isinstance(i, dict):
        return {"ok": False, "type": "gallery", "platform": "unknown", "title": url,
                "error": (e.strip().splitlines() or ["extraction failed"])[-1][:200],
                "hint": "yt-dlp couldn't read this - try Image Gallery mode (gallery-dl)."}
    fm = i.get("formats") or []
    heights = sorted({f["height"] for f in fm if f.get("height")}, reverse=True)
    if i.get("_type") == "playlist": t = "playlist"
    elif i.get("is_live"): t = "livestream"
    elif fm and all(f.get("vcodec") in (None, "none") for f in fm): t = "audio"
    else: t = "video"
    return {"ok": True, "type": t, "platform": i.get("extractor_key") or i.get("ie_key") or "Generic",
            "title": i.get("title"), "uploader": i.get("uploader") or i.get("channel"),
            "thumb": i.get("thumbnail"), "duration": i.get("duration"),
            "count": len(i.get("entries") or []), "heights": heights}


def build(url, o):
    out = Path(o.get("outdir") or DL)
    mode = o.get("mode", "video")
    extra = shlex.split(o.get("extra") or "")
    net = netopts(o)
    if mode == "gallery":
        c = GD + ["-d", str(out)]
        return c + net + extra + [url]
    DEF = "%(title)s [%(id)s].%(ext)s"; tpl = o.get("template") or DEF
    if o.get("playlist") and tpl == DEF: tpl = "%(playlist_title|Misc)s/%(playlist_index&{} - |)s" + DEF
    c = YT + ["--newline", "--progress-template", "download:PROG|%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s",
              "-o", str(out / tpl),
              "-N", str(o.get("fragments") or 4)]
    if not o.get("playlist"): c.append("--no-playlist")
    c += net
    if o.get("archive"): c += ["--download-archive", str(out / "archive.txt")]
    cont = o.get("container")
    if mode == "video":
        h, cd = str(o.get("quality") or "best"), o.get("codec", "")
        if not h.isdigit(): h = "best"  # empty/unknown value (e.g. preset height missing from the dropdown) -> no height cap
        r = "" if h == "best" else f"[height<={h}]"
        k = {"h264": "[vcodec^=avc]", "vp9": "[vcodec^=vp9]", "av1": "[vcodec^=av01]", "av01": "[vcodec^=av01]", "hevc": "[vcodec^=hev]"}.get(cd, "")
        f = f"bv*{r}{k}+ba/b{r}"
        if cont == "mp4" and cd in ("", "h264"):  # prefer mp4+m4a so ffmpeg only remuxes (fast, lossless)
            f = f"bv*{r}{k}[ext=mp4]+ba[ext=m4a]/" + f
        c += ["-f", f]
        if cont: c += ["--merge-output-format", cont]
    elif mode == "audio":
        c += ["-f", "ba/b", "-x", "--audio-format", cont or "mp3", "--audio-quality", o.get("aq") or "0"]
    elif mode == "subs":
        c += ["--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", o.get("langs") or "en.*",
              "--convert-subs", "srt", "--write-info-json"]
    if mode in ("video", "audio"):
        if o.get("thumb"): c.append("--embed-thumbnail")
        if o.get("meta"): c.append("--embed-metadata")
        if o.get("chapters"): c.append("--embed-chapters")
        if o.get("embedsubs") and mode == "video": c += ["--write-subs", "--embed-subs"]
        if o.get("split"): c.append("--split-chapters")
        if o.get("start") or o.get("end"):
            c += ["--download-sections", f"*{o.get('start') or 0}-{o.get('end') or 'inf'}", "--force-keyframes-at-cuts"]
    return c + extra + [url]


SEM = threading.Semaphore(3)  # max 3 jobs at once


def addfile(j, f, replace=False):
    if re.search(r"\.f[\w-]+\.\w+$", f) or len(j["files"]) > 500: return  # skip intermediate streams
    if replace and j["files"]: j["files"].pop()
    if f not in j["files"]: j["files"].append(f)
    j["file"] = f


def kill(p):  # kill yt-dlp AND the ffmpeg it spawned
    try:
        if os.name == "nt": subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else: os.killpg(p.pid, signal.SIGTERM)
    except Exception:
        try: p.terminate()
        except Exception: pass


def worker(jid):
    j = JOBS[jid]
    with SEM:
        try:
            Path(j["outdir"]).mkdir(parents=True, exist_ok=True)
            with LOCK:  # atomic with /api/cancel, so a cancel can't be overwritten by "downloading"
                if j["status"] == "cancelled": return
                p = subprocess.Popen(j["cmd"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                                     encoding="utf-8", errors="replace", env=ENV, **GROUP)
                j["proc"], j["status"] = p, "downloading"
            t0 = time.time()
            for line in p.stdout:
                if j["status"] == "cancelled": break
                line = ANSI.sub("", line.rstrip())
                if line.startswith("PROG|"):
                    _, pc, sp, eta = (line.split("|") + ["", "", ""])[:4]
                    try: j["pct"] = float(pc.strip().rstrip("%"))
                    except ValueError: pass
                    j["speed"], j["eta"] = sp.strip(), eta.strip()
                    j["overall"] = ((j["item"] - 1) + j["pct"] / 100) / j["total"] * 100 if j["total"] > 1 else j["pct"]
                elif line:
                    j["log"].append(line)
                    if len(j["log"]) > 800: del j["log"][:400]  # keep memory bounded during long jobs
                    if "[Merger]" in line or "[ExtractAudio]" in line or "[Metadata]" in line: j["status"] = "processing"
                    m = re.search(r"Downloading (?:item|video) (\d+) of (\d+)", line)
                    if m: j["item"], j["total"], j["pct"], j["status"] = int(m[1]), int(m[2]), 0, "downloading"
                    m = re.search(r'(?:Destination: |into ")(.+?)"?$', line) or re.search(r"\[download\] (.+) has already been downloaded", line)
                    if m: addfile(j, m.group(1), "[ExtractAudio]" in line)
                    elif j["mode"] == "gallery" and not line.startswith("["): addfile(j, line.lstrip("# "))
            p.wait()
            with LOCK:
                if j["status"] != "cancelled":
                    j["status"] = "done" if p.returncode == 0 else "error"
                    if p.returncode == 0: j["pct"], j["overall"], j["speed"], j["eta"] = 100, 100, "", ""
            if j["status"] == "done" and j["mode"] == "subs":  # subtitle runs print no "Destination:" line, so find the files by timestamp
                for ext in ("srt", "vtt"):
                    for f in sorted(Path(j["outdir"]).rglob("*." + ext)):
                        try:
                            if f.stat().st_mtime >= t0 - 2 and str(f) not in j["files"] and len(j["files"]) <= 500:
                                j["files"].append(str(f)); j["file"] = str(f)
                        except OSError: pass
        except Exception as e:
            j["status"] = "error"; j["log"].append(str(e))
        j["log"] = j["log"][-400:]


def pub(j):  # snapshot (lists copied) so worker threads can keep appending while we serialize
    d = {k: (list(v) if isinstance(v, list) else v) for k, v in list(j.items()) if k not in ("proc", "cmd")}
    return d | {"cmd": shlex.join(disp(j["cmd"]))}


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def guard(self):  # block DNS-rebinding / cross-site requests to this local server
        host = (self.headers.get("Host") or "").split(":")[0]
        org = self.headers.get("Origin")
        if host not in ("localhost", "127.0.0.1") or (org and urlparse_host(org) != self.headers.get("Host")):
            self.send_error(403); return False
        return True

    def send(self, data, code=200, ctype="application/json"):
        b = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if not self.guard(): return
        p = self.path.split("?")[0]
        if p == "/": self.send((ROOT / "index.html").read_bytes(), ctype="text/html; charset=utf-8")
        elif p == "/api/status": self.send(status())
        elif p == "/api/jobs":
            with LOCK: self.send([pub(j) for j in list(JOBS.values())])
        elif p == "/api/sites":
            if "sites" not in CACHE:
                CACHE["sites"] = sorted({l.strip() for l in run(YT + ["--list-extractors"], 60)[1].splitlines() if l.strip()})
            self.send(CACHE["sites"])
        elif p.startswith("/file/"):  # preview finished downloads (supports seeking via Range)
            try:
                _, _, jid, n = p.split("/"); f = Path(JOBS[jid]["files"][int(n)]); assert f.is_file()
            except Exception: return self.send_error(404)
            import mimetypes
            size = f.stat().st_size; a, z = 0, size - 1
            m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            if m:
                if m[1]: a = int(m[1]); z = min(int(m[2]), z) if m[2] else z
                elif m[2]: a = max(0, size - int(m[2]))
            try:
                self.send_response(206 if m else 200)
                self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
                self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(z - a + 1))
                if m: self.send_header("Content-Range", f"bytes {a}-{z}/{size}")
                self.end_headers()
                with open(f, "rb") as fh:
                    fh.seek(a); left = z - a + 1
                    while left > 0:
                        b = fh.read(min(65536, left))
                        if not b: break
                        self.wfile.write(b); left -= len(b)
            except OSError: pass
        else: self.send_error(404)

    def do_POST(self):
        if not self.guard(): return
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            self.route(self.path, b)
        except Exception as e:  # bad JSON, unclosed quote in "extra flags", etc. -> JSON error instead of a dropped connection
            try: self.send({"ok": False, "error": f"{type(e).__name__}: {e}", "cmd": "", "args": []}, 400)
            except OSError: pass

    def route(self, p, b):
        if p == "/api/inspect": self.send(inspect(b["url"], b.get("opts")))
        elif p == "/api/command": a = disp(build(b["url"] or "<URL>", b["opts"])); self.send({"cmd": shlex.join(a), "args": a})
        elif p == "/api/update": self.send(update())
        elif p == "/api/download":
            o = b["opts"]
            cmds = [(u, build(u, o)) for u in b["urls"]]  # build everything first so one bad option doesn't leave a half-queued batch
            ids = []
            for u, cmd in cmds:
                jid = uuid.uuid4().hex[:8]
                with LOCK:
                    JOBS[jid] = {"id": jid, "url": u, "cmd": cmd, "proc": None, "status": "queued", "pct": 0, "speed": "", "eta": "",
                                 "log": [], "file": "", "files": [], "overall": 0, "item": 0, "total": 0, "mode": o.get("mode"), "meta": b.get("meta", {}).get(u, {}), "outdir": str(o.get("outdir") or DL)}
                threading.Thread(target=worker, args=(jid,), daemon=True).start(); ids.append(jid)
            self.send({"ids": ids})
        elif p == "/api/cancel":
            with LOCK:
                j = JOBS.get(b["id"])
                if j and j["status"] in ("queued", "downloading", "processing"):
                    j["status"] = "cancelled"
                    if j.get("proc"): kill(j["proc"])
            self.send({"ok": True})
        elif p == "/api/open":
            j = JOBS.get(b["id"])
            d = Path(j["file"]).parent if j and j["file"] else Path(j["outdir"]) if j else DL
            d.mkdir(parents=True, exist_ok=True)
            if os.name == "nt": os.startfile(d)
            else: subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(d)])
            self.send({"ok": True})
        elif p == "/api/clear":
            with LOCK:
                for k in [k for k, j in JOBS.items() if j["status"] in ("done", "error", "cancelled")]: del JOBS[k]
            self.send({"ok": True})
        else: self.send_error(404)


def urlparse_host(o):
    return o.split("://", 1)[-1]


if __name__ == "__main__":
    threading.Thread(target=status, daemon=True).start()  # warm the version/update cache without blocking startup
    socketserver.ThreadingTCPServer.allow_reuse_address = os.name != "nt"
    try: srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), H)
    except OSError:
        print("OmniGrab is already running - opening it."); webbrowser.open(f"http://localhost:{PORT}"); sys.exit()
    print(f"OmniGrab Studio -> http://localhost:{PORT}   (saving to {DL})   Close this window to stop.")
    srv.daemon_threads = True
    threading.Timer(0.8, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
