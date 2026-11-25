# The Séance App

One Spec, Two Ghosts, runnable. A stdlib-only Python server (no dependencies)
that serves the séance page and runs the show: the persona spec from
`../.kiro/specs/dagmas-persona/spec.md` is loaded verbatim as the system prompt
for two different models (Google Gemini + a second model via OpenRouter),
which judge songs from the author's Song Selector catalog independently,
argue when they split, and take the visitor's votes.

## Run it

```sh
# from the repo root — keys live in ./.env (mode 600, gitignored)
python3 app/server.py
# → http://127.0.0.1:8790/   (port override: OSTG_PORT=8791)
```

## Pieces

- `server.py` — the whole server: page, `/api/summon`, `/api/argue`,
  `/api/vote`, `/api/reveal`, `/api/scoreboard`, and Range-capable audio.
- `index.html` — the séance page. It auto-plays: knock once and the full
  show runs even if the visitor never votes.
- `songs.json` — the six catalog takes on the table (titles + the Song
  Selector's own measurements, which form each ghost's briefing sheet).
- `songs/*.m4a` — the takes themselves, copied from the Song Selector cache.
  Gitignored (the catalog is the author's music library, not source code);
  on the author's machine they are copied from `~/song-selector-app/data/cache`.
- `data/scoreboard.json` — runtime state: the blind-vote scoreboard (gitignored).
- `runs.jsonl` — the séance log: every completed summon/argument, with both
  verdicts. This is the experiment's lab notebook.

Speaking order alternates every séance — whichever ghost speaks first tends to
win the blind "most Dagmas" vote, so the spec's fairness fix is structural,
not promised.
