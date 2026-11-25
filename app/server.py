#!/usr/bin/env python3
"""One Spec, Two Ghosts — the séance server.

Stdlib-only. Serves the séance page and the JSON endpoints that run the show:
two models, one persona spec (../.kiro/specs/dagmas-persona/spec.md, loaded
verbatim as the system prompt for both), independent verdicts, one argument
round on a split, visitor votes, and a blind-vote scoreboard.

Keys come from the repo-root .env (mode 600, gitignored), resolved from the
hub vault / the Dagmas bot's own env at setup time. Never committed.
"""
import json
import os
import random
import re
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(APP_DIR)
SPEC_PATH = os.path.join(REPO_DIR, ".kiro", "specs", "dagmas-persona", "spec.md")
SONGS_PATH = os.path.join(APP_DIR, "songs.json")
DATA_DIR = os.path.join(APP_DIR, "data")
SCOREBOARD_PATH = os.path.join(DATA_DIR, "scoreboard.json")
RUNS_PATH = os.path.join(APP_DIR, "runs.jsonl")
PORT = int(os.environ.get("OSTG_PORT", "8790"))


def load_env():
    env = {}
    for path in (os.path.join(REPO_DIR, ".env"), os.path.join(APP_DIR, ".env")):
        if os.path.exists(path):
            for line in open(path):
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
    return env


ENV = load_env()
GEMINI_KEY = ENV.get("GEMINI_API_KEY", "")
OPENROUTER_KEY = ENV.get("OPENROUTER_API_KEY", "")

GEMINI_MODELS = ["gemini-3.5-flash", "gemini-3.1-flash-lite"]
OPENROUTER_MODELS = ["nvidia/nemotron-3-ultra-550b-a55b:free",
                     "baidu/ernie-5.5-flash-preview:free"]
GHOST_NAMES = {"gemini": "Google Gemini", "openrouter": "OpenRouter ghost"}

SPEC = open(SPEC_PATH).read()
SONGS = json.load(open(SONGS_PATH))

_lock = threading.Lock()
_sessions = {}
_seance_counter = [0]


def load_scoreboard():
    try:
        return json.load(open(SCOREBOARD_PATH))
    except Exception:
        return {"blind_votes": {}, "seances": 0}


def save_scoreboard(sb):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = SCOREBOARD_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(sb, f, indent=1)
    os.replace(tmp, SCOREBOARD_PATH)


def log_run(rec):
    rec = dict(rec, ts=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    with _lock:
        with open(RUNS_PATH, "a") as f:
            f.write(json.dumps(rec) + "\n")


# ---------------------------------------------------------------- model calls

def call_gemini(system, user):
    last_err = None
    for model in GEMINI_MODELS * 2:  # one retry per model — free endpoints are flaky
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": user}]}],
            "generationConfig": {"maxOutputTokens": 400, "temperature": 0.9,
                                 "thinkingConfig": {"thinkingLevel": "minimal"}},
        }
        req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers={"x-goog-api-key": GEMINI_KEY,
                                              "Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=90))
            parts = r["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
            if text:
                return text, model
            last_err = "empty text"
        except Exception as e:  # noqa: BLE001 - fall through to the fallback model
            last_err = f"{type(e).__name__}: {e}"
    raise RuntimeError(f"gemini failed: {last_err}")


def call_openrouter(system, user):
    last_err = None
    for model in OPENROUTER_MODELS * 2:  # one retry per model — free endpoints are flaky
        body = {"model": model,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
                "max_tokens": 500, "temperature": 0.9}
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
                                     data=json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + OPENROUTER_KEY,
                                              "Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=120))
            text = (r["choices"][0]["message"].get("content") or "").strip()
            if text:
                return text, model
            last_err = "empty content"
        except Exception as e:  # noqa: BLE001
            last_err = f"{type(e).__name__}: {e}"
    raise RuntimeError(f"openrouter failed: {last_err}")


CALLERS = {"gemini": call_gemini, "openrouter": call_openrouter}


# ---------------------------------------------------------------- spec + prompts

def dial_lines(dials):
    def band(v, low, mid, high):
        return low if v <= 3 else (mid if v <= 7 else high)
    s = int(dials.get("smugness", 7))
    m = int(dials.get("mercy", 5))
    c = int(dials.get("cruelty", 5))
    return (
        "\n\nTONIGHT'S DIALS (set by the visitor at the séance table — these govern you now):\n"
        f"SMUGNESS {s}/10 — " + band(s,
            "tonight you are almost humble, for you. The condescension stays in its box.",
            "your usual smug self: the condescension is worn openly.",
            "maximum smugness tonight. You are the only competent presence at this table and everyone should feel it.") + "\n"
        f"MERCY {m}/10 — " + band(m,
            "almost no mercy tonight. A borderline song has to earn its life; when in real doubt you lean CUT — but a song you truly cannot judge is still UNSURE, never a cut.",
            "a fair measure of mercy: a borderline song gets the benefit of one honest doubt before the graveyard.",
            "deep mercy tonight. Borderline songs live: lean KEEP or UNSURE over CUT unless the sheet is damning.") + "\n"
        f"ROAST CRUELTY {c}/10 — " + band(c,
            "velvet gloves tonight. Tease like a fond aunt; the jabs barely leave a mark.",
            "your normal edge: the jabs are sharp but they are seasoning, not the meal.",
            "the gloves are off tonight. Cruelty is permitted to be the point of the joke, as long as it stays on the song and its choices.")
    )


def briefing(song):
    a = song["analysis"]
    chords = ", ".join(a.get("chords") or [])
    return (
        "THE SÉANCE SHEET — the song on the table:\n"
        f"Title: {song['title']}\n"
        f"Style, in the catalog's own words: {song['tags']}\n"
        f"The Song Selector's measurements: musicality {a['score']}/1.00 (fit {a['fit']}, movement {a['movement']}, richness {a['richness']}, "
        f"dynamics {a['dynamics']}), key {a['key']}, tempo about {a['bpm']} BPM, chords {chords}.\n"
        "This take has never been rated by a human.\n"
        "Give your verdict now, on your own — the other ghost has not spoken and you cannot hear them.\n"
        "Format: first line \"VERDICT: KEEP\" (or CUT, or UNSURE), then your reason in one or two sentences, "
        "in character, plain text."
    )


VERDICT_RE = re.compile(r"VERDICT[:\s]*(KEEP|CUT|UNSURE)", re.I)


def parse_verdict(text):
    m = VERDICT_RE.search(text)
    verdict = m.group(1).upper() if m else "UNSURE"  # unparseable = unsure = human review, never a cut
    reason = VERDICT_RE.sub("", text, count=1) if m else text
    reason = reason.strip(" \n:—-")
    reason = re.sub(r"\*+", "", reason).strip()
    return verdict, reason


def argue_prompt(other_v, other_r, own_v, own_r):
    return (
        f"The other ghost has spoken. Their verdict: {other_v}. Their reason: \"{other_r}\"\n"
        f"You said {own_v}: \"{own_r}\"\n"
        "One brief rebuttal — answer their actual point, stay in character, one or two sentences, plain text. "
        "End by leaving the decision to the human at the table."
    )


# ---------------------------------------------------------------- séance flow

def run_summon(song_id, dials):
    song = next((s for s in SONGS if s["id"] == song_id), None) or random.choice(SONGS)
    with _lock:
        _seance_counter[0] += 1
        n = _seance_counter[0]
    # Speaking order alternates every séance (fairness: first speaker tends to win the blind vote).
    slot_family = ["gemini", "openrouter"] if n % 2 == 1 else ["openrouter", "gemini"]
    system = SPEC + dial_lines(dials)
    user = briefing(song)
    results = {}

    def ask(slot):
        fam = slot_family[slot]
        try:
            text, model = CALLERS[fam](system, user)
            v, r = parse_verdict(text)
            results[slot] = {"family": fam, "model": model, "verdict": v, "reason": r}
        except Exception as e:  # noqa: BLE001
            print(f"[seance] ghost {fam} failed: {e}", flush=True)
            results[slot] = {"family": fam, "model": None, "verdict": "UNSURE",
                             "reason": "The veil stayed shut on that one — no answer came through.",
                             "error": str(e)[:200]}

    threads = [threading.Thread(target=ask, args=(i,)) for i in (0, 1)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    sid = f"s{int(time.time())}-{n}"
    split = results[0]["verdict"] != results[1]["verdict"]
    sess = {"id": sid, "song": song, "dials": dials, "slots": [results[0], results[1]],
            "split": split, "argued": False, "votes": {}}
    with _lock:
        _sessions[sid] = sess
        sb = load_scoreboard()
        sb["seances"] = sb.get("seances", 0) + 1
        save_scoreboard(sb)
    return sess


def run_argument(sess):
    a, b = sess["slots"]
    system = SPEC + dial_lines(sess["dials"])
    out = {}

    def rebut(slot, own, other):
        try:
            text, model = CALLERS[own["family"]](system, argue_prompt(
                other["verdict"], other["reason"], own["verdict"], own["reason"]))
            out[slot] = re.sub(r"\*+", "", text).strip()
        except Exception:  # noqa: BLE001
            out[slot] = "The ghost glares through the veil and says nothing printable."

    threads = [threading.Thread(target=rebut, args=(0, a, b)),
               threading.Thread(target=rebut, args=(1, b, a))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    sess["argued"] = True
    sess["rebuttals"] = [out[0], out[1]]
    log_run({"session": sess["id"], "song": sess["song"]["title"],
             "ghostA": {"model": a["model"], "verdict": a["verdict"], "reason": a["reason"]},
             "ghostB": {"model": b["model"], "verdict": b["verdict"], "reason": b["reason"]},
             "agree": not sess["split"], "argument": True,
             "rebuttalA": out[0], "rebuttalB": out[1]})
    return sess


def public_session(sess, reveal=False):
    d = {"session": sess["id"], "song": {k: sess["song"][k] for k in ("id", "title", "audio", "tags")},
         "analysis": sess["song"]["analysis"], "split": sess["split"],
         "ghosts": [{"verdict": g["verdict"], "reason": g["reason"],
                     **({"error": g["error"]} if g.get("error") else {})} for g in sess["slots"]]}
    if sess.get("rebuttals"):
        d["rebuttals"] = sess["rebuttals"]
    if reveal:
        d["models"] = [g["model"] for g in sess["slots"]]
        d["scoreboard"] = load_scoreboard()
    return d


# ---------------------------------------------------------------- HTTP layer

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # quiet
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path in ("/", "/seance"):
            html = open(os.path.join(APP_DIR, "index.html"), "rb").read()
            self._send(200, html, "text/html; charset=utf-8")
        elif self.path == "/api/songs":
            self._send(200, [{"id": s["id"], "title": s["title"]} for s in SONGS])
        elif self.path == "/api/scoreboard":
            self._send(200, load_scoreboard())
        elif self.path.startswith("/songs/"):
            self._serve_audio(os.path.basename(self.path))
        else:
            self._send(404, {"error": "not found"})

    def _serve_audio(self, name):
        path = os.path.join(APP_DIR, "songs", name)
        if not os.path.exists(path):
            return self._send(404, {"error": "no such song"})
        size = os.path.getsize(path)
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        status = 200
        if rng and rng.startswith("bytes="):
            try:
                a, b = rng[6:].split("-", 1)
                start = int(a) if a else 0
                end = int(b) if b else size - 1
                status = 206
            except Exception:  # noqa: BLE001
                start, end, status = 0, size - 1, 200
        end = min(end, size - 1)
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", "audio/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(65536, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def do_POST(self):
        try:
            body = self._json_body()
        except Exception:  # noqa: BLE001
            return self._send(400, {"error": "bad json"})
        if self.path == "/api/summon":
            dials = body.get("dials") or {}
            sess = run_summon(body.get("songId"), dials)
            if not sess["split"]:
                log_run({"session": sess["id"], "song": sess["song"]["title"],
                         "ghostA": {"model": sess["slots"][0]["model"], "verdict": sess["slots"][0]["verdict"],
                                    "reason": sess["slots"][0]["reason"]},
                         "ghostB": {"model": sess["slots"][1]["model"], "verdict": sess["slots"][1]["verdict"],
                                    "reason": sess["slots"][1]["reason"]},
                         "agree": True, "argument": False})
            self._send(200, public_session(sess))
        elif self.path == "/api/argue":
            sess = _sessions.get(body.get("sessionId"))
            if not sess:
                return self._send(404, {"error": "no session"})
            if sess["split"] and not sess["argued"]:
                run_argument(sess)
            self._send(200, public_session(sess))
        elif self.path == "/api/vote":
            sess = _sessions.get(body.get("sessionId"))
            if not sess:
                return self._send(404, {"error": "no session"})
            kind, choice = body.get("kind"), body.get("choice")
            if kind == "blind" and choice in ("A", "B") and "blind" not in sess["votes"]:
                model = sess["slots"][0 if choice == "A" else 1]["model"] or "unknown"
                with _lock:
                    sb = load_scoreboard()
                    sb["blind_votes"][model] = sb["blind_votes"].get(model, 0) + 1
                    save_scoreboard(sb)
                sess["votes"]["blind"] = choice
            elif kind == "decider" and choice in ("keep", "cut"):
                sess["votes"]["decider"] = choice
            self._send(200, {"ok": True, "scoreboard": load_scoreboard()})
        elif self.path == "/api/reveal":
            sess = _sessions.get(body.get("sessionId"))
            if not sess:
                return self._send(404, {"error": "no session"})
            self._send(200, public_session(sess, reveal=True))
        else:
            self._send(404, {"error": "not found"})


if __name__ == "__main__":
    print(f"One Spec, Two Ghosts — séance server on :{PORT} "
          f"(gemini key {'ok' if GEMINI_KEY else 'MISSING'}, openrouter key {'ok' if OPENROUTER_KEY else 'MISSING'})")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
