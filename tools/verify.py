#!/usr/bin/env python
"""verify.py — reproducible acceptance harness for the pixel-rainforest-musicviz task package.

    python tools/verify.py            # everything + verification-evidence.json
    python tools/verify.py --layout   # required paths only
"""
import base64
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORE_PATH = os.path.join(ROOT, "inputs", "audio", "score.json")
SOL = os.path.join(ROOT, "solution")
EVID = os.path.join(ROOT, "evidence")
FRAMES = os.path.join(ROOT, "inputs", "design", "frames")
PORT = 8088
KEY_TIMES_MS = [0, 6000, 15000, 29000]
VW, VH = 960, 540

REQUIRED = [
    "README.md", "LICENSE", "PROVENANCE.md", "rubric.md", "verification-evidence.json",
    "task/brief.md", "inputs/audio/score.json", "inputs/audio/synth-spec.md",
    "inputs/design/poster.png",
    "inputs/design/frames/t_0000.png", "inputs/design/frames/t_6000.png",
    "inputs/design/frames/t_15000.png", "inputs/design/frames/t_29000.png",
    "solution/README.md", "solution/index.html", "solution/visuals.js", "solution/audio.js",
    "solution/app.js", "solution/styles.css", "solution/data.js",
    "tools/gen_score.py", "tools/build_data_js.py", "tools/capture_frames.py", "tools/verify.py",
    "evidence/shot_1440.png", "evidence/shot_768.png", "evidence/shot_390.png",
]
results = []


def check(name, ok, detail=""):
    results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + ((" :: " + str(detail)[:200]) if detail and not ok else ""))
    return bool(ok)


# ----------------------------------------------------------------------------- independent eval of score.json
def env_of(ev, t):
    u = t - ev["t"]
    if u < 0:
        return 0.0
    if ev["type"] == "pad":
        if u > ev["dur"]:
            return 0.0
        a = min(1.0, u / 0.18)
        rr = min(1.0, (ev["dur"] - u) / 0.28)
        return ev["vel"] * max(0.0, min(a, rr))
    d = ev.get("dur", 0.2)
    if u > d:
        return 0.0
    x = u / d
    return ev["vel"] * math.exp(-3.0 * x) * (1 - x)


def audio_rms(score, t):
    by = {k: [] for k in ("pad", "bass", "kick", "snare", "hat", "arp")}
    for e in score["events"]:
        by[e["type"]].append(e)
    L = {k: max((env_of(e, t) for e in by[k]), default=0.0) for k in by}
    return math.sqrt((0.9 * L["pad"]) ** 2 + (0.6 * L["bass"]) ** 2 + (0.8 * L["kick"]) ** 2
                     + (0.55 * L["snare"]) ** 2 + (0.25 * L["hat"]) ** 2 + (0.4 * L["arp"]) ** 2)


# ----------------------------------------------------------------------------- CDP browser
class Browser:
    def __init__(self, profile=None):
        self.edge = os.environ.get("VERIFY_BROWSER") or self._find_browser()
        self.port = 9970 + (os.getpid() % 200)
        self.profile = profile or tempfile.mkdtemp(prefix="mv_verify_")
        self.own_profile = profile is None
        self.proc = subprocess.Popen(
            [self.edge, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
             "--remote-allow-origins=*", f"--remote-debugging-port={self.port}",
             f"--user-data-dir={self.profile}", "--window-size=960,540", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        info = None
        for _ in range(150):
            try:
                info = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/version", timeout=1).read())
                break
            except Exception:
                time.sleep(0.2)
        if not info:
            raise RuntimeError("headless browser did not start: " + self.edge)
        import websocket
        self.ws = websocket.create_connection(info["webSocketDebuggerUrl"], timeout=300)
        self.n = 0
        tg = self._send("Target.createTarget", {"url": "about:blank"})
        self.session = self._send("Target.attachToTarget", {"targetId": tg["targetId"], "flatten": True})["sessionId"]
        self._send("Page.enable", session=self.session)
        self._send("Runtime.enable", session=self.session)

    @staticmethod
    def _find_browser():
        for c in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"):
            if os.path.exists(c):
                return c
        for nm in ("msedge", "chrome", "chromium", "chromium-browser", "google-chrome"):
            p = shutil.which(nm)
            if p:
                return p
        raise RuntimeError("no Chromium-based browser found; set VERIFY_BROWSER")

    def _send(self, method, params=None, session=None):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        deadline = time.time() + 300
        while time.time() < deadline:
            resp = json.loads(self.ws.recv())
            if resp.get("id") == self.n:
                if "error" in resp:
                    raise RuntimeError(f"{method}: {resp['error']}")
                return resp.get("result", {})
        raise RuntimeError("CDP timeout: " + method)

    def viewport(self, w, h):
        self._send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False}, session=self.session)

    def go(self, url, settle=0.15):
        self._send("Page.navigate", {"url": url}, session=self.session)
        time.sleep(settle)
        self.wait_for("document.readyState === 'complete' && !!window.__mv", 30.0)

    def wait_for(self, expr, timeout=10.0):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.ev("(function(){try{return !!(" + expr + ");}catch(e){return false;}})()"):
                    return True
            except Exception:
                pass
            time.sleep(0.15)
        return False

    def ev(self, expr):
        r = self._send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True}, session=self.session)
        if "exceptionDetails" in r:
            raise RuntimeError("JS error: " + json.dumps(r["exceptionDetails"], ensure_ascii=False)[:300])
        return r["result"].get("value")

    def diag(self):
        ok = self.wait_for("document.getElementById('diag') && document.getElementById('diag').textContent.length > 10", 8.0)
        if not ok:
            raise RuntimeError("diag missing; errors: " + str(self.ev("JSON.stringify(window.__errors||[])")))
        return json.loads(self.ev("document.getElementById('diag').textContent"))

    def shot(self, path):
        r = self._send("Page.captureScreenshot", {"format": "png"}, session=self.session)
        with open(path, "wb") as f:
            f.write(base64.b64decode(r["data"]))

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass
        try:
            self.proc.terminate(); self.proc.wait(timeout=5)
        except Exception:
            pass
        if self.own_profile:
            shutil.rmtree(self.profile, ignore_errors=True)


def serve(directory, port):
    import http.server
    import socketserver

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=directory, **k)

        def log_message(self, *a):
            pass

        def handle_one_request(self):
            try:
                super().handle_one_request()
            except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, TimeoutError):
                self.close_connection = True

    class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    httpd = Server(("127.0.0.1", port), Quiet)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    only_layout = "--layout" in sys.argv
    os.makedirs(EVID, exist_ok=True)
    missing = [p for p in REQUIRED if not os.path.exists(os.path.join(ROOT, p))]
    check("layout: all %d required paths exist" % len(REQUIRED), not missing, missing)
    if only_layout:
        return 0 if not missing else 1

    S = json.load(open(SCORE_PATH, encoding="utf-8"))
    m = S["meta"]
    evid = {"score": {}, "verify_mode": {}, "frames": {}, "interactions": {}, "screenshots": {}, "checks": results}

    # ---------------- 1. score.json ----------------
    check("score: bpm 96 / bars 12 / beat 0.625 / bar 2.5 / duration 30.0",
          m["bpm"] == 96 and m["bars"] == 12 and abs(m["beat_sec"] - 0.625) < 1e-12 and abs(m["bar_sec"] - 2.5) < 1e-12 and abs(m["duration_sec"] - 30.0) < 1e-12, m)
    beats = S["beats"]
    check("score: 48 beats at k*0.625 s", len(beats) == 48 and all(abs(beats[i] - i * 0.625) < 1e-9 for i in range(48)))
    counts = {}
    for e in S["events"]:
        counts[e["type"]] = counts.get(e["type"], 0) + 1
    check("score: event counts pad 12 / bass 24 / kick 24 / snare 24 / hat 48 / arp 80",
          counts == {"pad": 12, "bass": 24, "kick": 24, "snare": 24, "hat": 48, "arp": 80}, counts)
    check("score: 212 events, all 0 <= t < 30 and end <= 30",
          len(S["events"]) == 212 and all(0 <= e["t"] < 30.0 and e["t"] + e.get("dur", 0) <= 30.0 + 1e-6 for e in S["events"]))
    check("score: progression has 12 chords (C Am F G x3)", len(m["progression"]) == 12 and m["progression"] == ["C", "Am", "F", "G"] * 3)
    check("score: pad events carry 3 MIDI notes each", all(e["type"] != "pad" or len(e["notes"]) == 3 for e in S["events"]))
    check("score: arp notes all in 60..96", all(e["type"] != "arp" or 60 <= e["note"] <= 96 for e in S["events"]))
    evid["score"] = {"events": len(S["events"]), "counts": counts, "beats": len(beats)}

    djs = open(os.path.join(SOL, "data.js"), encoding="utf-8").read()
    packed = json.loads(djs[djs.index("{"): djs.rindex("}") + 1])
    check("data.js mirrors score.json", packed == S)

    ext = []
    for fn in ("index.html", "app.js", "visuals.js", "audio.js", "styles.css"):
        txt = open(os.path.join(SOL, fn), encoding="utf-8").read()
        ext += [fn + ":" + mm.group(0) for mm in re.finditer(r"https?://[^\s\"'<>)]+", txt)]
    check("static: solution has zero http(s) references", not ext, ext)

    base = f"http://127.0.0.1:{PORT}/index.html"
    httpd = serve(SOL, PORT)
    br = None
    try:
        br = Browser()
        br.viewport(VW, VH)

        # ---------------- 2. ?verify=1 (900-frame deterministic pass) ----------------
        br.go(base + "?verify=1")
        ok = br.wait_for("window.__verifyResult", 120.0)
        res = json.loads(br.ev("JSON.stringify(window.__verifyResult || null)")) if ok else None
        check("verify mode produced a result", res is not None)
        if res:
            evid["verify_mode"] = res
            check("verify: frames == 900, fps == 30", res["frames"] == 900 and res["fps"] == 30, res)
            check("verify: durationMs == 30000, bpm 96, beats 48", res["durationMs"] == 30000 and res["bpm"] == 96 and res["beats"] == 48, res)
            check("verify: visual-energy vs audio-RMS correlation >= 0.85", res["corr"] >= 0.85, res["corr"])
            check("verify: every beat's energy peak within 33.34 ms of the beat grid", res["maxPeakOffsetMs"] <= 33.34, res["maxPeakOffsetMs"])
            check("verify: aggHash is 8 hex chars", bool(re.fullmatch(r"[0-9a-f]{8}", res["aggHash"])), res["aggHash"])
            check("verify: mean luminance in a sane range (0.05..0.6)", 0.05 <= res["lumMean"] <= 0.6, res["lumMean"])
            # determinism: a second full pass must produce the same aggregate hash
            br.go(base + "?verify=1")
            ok2 = br.wait_for("window.__verifyResult", 120.0)
            res2 = json.loads(br.ev("JSON.stringify(window.__verifyResult || null)")) if ok2 else None
            check("verify: second pass aggHash identical (deterministic)",
                  res2 is not None and res2["aggHash"] == res["aggHash"] and res2["corr"] == res["corr"], (res.get("aggHash"), res2 and res2.get("aggHash")))
            evid["verify_mode"]["aggHash_run2"] = res2["aggHash"] if res2 else None

        # cross-check audio RMS formula: page MVVIS.audioRms(t) vs independent Python replica
        br.go(base + "?t=0")
        ok_rms = True
        worst = 0.0
        for tt in (0.10, 0.625, 2.50, 12.30, 23.45, 29.90):
            got = br.ev("window.MVVIS.audioRms(%s)" % tt)
            exp = audio_rms(S, tt)
            worst = max(worst, abs(got - exp))
            if abs(got - exp) > 1e-9:
                ok_rms = False
        check("audio proxy: MVVIS.audioRms(t) equals independent Python replica at 6 sample times", ok_rms, worst)

        # ---------------- 3. keyframe pixel comparison ----------------
        from PIL import Image, ImageChops
        for t in KEY_TIMES_MS:
            br.go(f"{base}?clean=1&t={t}")
            shot_path = os.path.join(EVID, "verify_t%04d.png" % t)
            br.shot(shot_path)
            ref = Image.open(os.path.join(FRAMES, "t_%04d.png" % t)).convert("RGB")
            act = Image.open(shot_path).convert("RGB")
            same = ref.size == act.size == (VW, VH)
            ratio = 1.0
            if same:
                hist = ImageChops.difference(ref, act).convert("L").histogram()
                ratio = sum(hist[13:]) / float(VW * VH)
            sim = 1.0 - ratio
            evid["frames"]["t%04d" % t] = {"similarity": round(sim, 5), "same_size": same}
            check("frame t=%d ms: 960x540 and pixel similarity >= 0.985" % t, same and sim >= 0.985, round(sim, 5))

        # ---------------- 4. interactions ----------------
        inter = {}
        br.viewport(1280, 900)
        br.go(base + "?diag=1")
        br.wait_for("document.getElementById('diag')", 8.0)
        br.ev("document.getElementById('btn-play').click()")
        time.sleep(0.6)
        t_play = br.ev("window.__mv.state.t")
        br.ev("document.getElementById('btn-play').click()")
        tp1 = br.ev("window.__mv.state.t"); time.sleep(0.3); tp2 = br.ev("window.__mv.state.t")
        ok_play = 250 <= t_play <= 950 and tp1 == tp2
        inter["play_pause"] = {"t_after_0.6s": t_play, "paused": [tp1, tp2], "ok": ok_play}
        check("interaction: play advances t in real time, pause freezes", ok_play, inter["play_pause"])
        # scrub to 12000
        scr = br.ev("(function(){ var s=document.getElementById('scrub'); s.value='12000'; s.dispatchEvent(new Event('input',{bubbles:true})); return {t:window.__mv.state.t, tc:document.getElementById('timecode').textContent}; })()")
        check("interaction: scrub to 12000 -> t=12000, timecode 12.000s", scr["t"] == 12000 and scr["tc"] == "12.000s", scr)
        # layer toggle: rain off changes the frame hash
        lay = br.ev("(function(){ var h0=window.__mv.frameStats().hash; document.querySelector('.layer[data-layer=\"rain\"]').click(); var s=window.__mv.state; var h1=window.__mv.frameStats().hash; return {rain:s.layers.rain, pressed:document.querySelector('.layer[data-layer=\"rain\"]').getAttribute('aria-pressed'), h0:h0, h1:h1}; })()")
        check("interaction: layer chip '雨丝' toggles flag, aria-pressed and frame hash", lay["rain"] is False and lay["pressed"] == "false" and lay["h0"] != lay["h1"], lay)
        # mute toggle
        mu = br.ev("(function(){ document.getElementById('btn-mute').click(); var s=window.__mv.state; return {muted:s.muted, pressed:document.getElementById('btn-mute').getAttribute('aria-pressed')}; })()")
        check("interaction: mute button toggles muted + aria-pressed", mu["muted"] is True and mu["pressed"] == "true", mu)
        # space toggles play
        sp = br.ev("(function(){ window.__mv.pause(); document.dispatchEvent(new KeyboardEvent('keydown',{key:' ',code:'Space',bubbles:true})); var a=window.__mv.state.playing; document.dispatchEvent(new KeyboardEvent('keydown',{key:' ',code:'Space',bubbles:true})); var b=window.__mv.state.playing; window.__mv.pause(); return {after:a, after2:b}; })()")
        check("interaction: Space toggles playing", sp["after"] is True and sp["after2"] is False, sp)
        # audio support flag + export button presence
        audio_ok = br.ev("!!window.__mv.audioSupported")
        export_ok = br.ev("typeof window.__mv.exportWebm === 'function' && !!document.getElementById('btn-export')")
        check("interaction: WebAudio supported in this browser and export entry present", bool(audio_ok) and bool(export_ok), (audio_ok, export_ok))
        evid["interactions"] = inter

        # ---------------- 5. screenshots ----------------
        from PIL import ImageStat
        for w, h, name in ((1440, 900, "shot_1440.png"), (768, 1024, "shot_768.png"), (390, 844, "shot_390.png")):
            br.viewport(w, h)
            br.go(base + "?t=12000&diag=1")
            sw = br.ev("document.documentElement.scrollWidth")
            iw = br.ev("window.innerWidth")
            br.shot(os.path.join(EVID, name))
            im = Image.open(os.path.join(EVID, name)).convert("L")
            st = ImageStat.Stat(im)
            blank = st.stddev[0] < 6
            evid["screenshots"][name] = {"width": im.size[0], "height": im.size[1], "scrollWidth": sw, "innerWidth": iw,
                                         "gray_stddev": round(st.stddev[0], 2), "rendered": not blank}
            check("viewport %dx%d: no horizontal overflow" % (w, h), sw <= iw, (sw, iw))
            check("viewport %dx%d: screenshot rendered (not blank)" % (w, h), (not blank) and im.size == (w, h), (im.size, round(st.stddev[0], 2)))
    finally:
        if br:
            br.close()
        httpd.shutdown()

    n_ok = sum(1 for r in results if r["ok"])
    evid["checks"] = results
    evid["summary"] = {"total": len(results), "passed": n_ok, "failed": len(results) - n_ok, "all_passed": n_ok == len(results)}
    evid["environment"] = {"python": sys.version.split()[0], "browser": getattr(br, "edge", "n/a") if br else "n/a"}
    with open(os.path.join(ROOT, "verification-evidence.json"), "w", encoding="utf-8") as f:
        json.dump(evid, f, ensure_ascii=False, indent=1)
    print("-" * 60)
    print(("ALL CHECKS PASSED (%d/%d)" if n_ok == len(results) else "FAILED (%d/%d passed)") % (n_ok, len(results)))
    return 0 if n_ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
