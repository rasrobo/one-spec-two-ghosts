# Public Deployment — Design

<!-- DRAFT — prepared 2026-11-28 while the first Kiro CLI session awaits
     sign-in approval. To be finalized in-session with Kiro and then moved
     into the repo at .kiro/specs/public-deployment/design.md. -->

## Overview

Minimal-change deployment: the server already takes `OSTG_PORT` and
reads keys from `./.env`. We add a bind-address variable, a `/health`
route, and a start script. No framework, no dependencies, no behavior
change to the séance itself.

## Changes

1. **Bind address** — `server.py` reads `OSTG_HOST` (default
   `127.0.0.1`) and passes it to the HTTP server bind. Local use is
   unchanged; a public deploy sets `OSTG_HOST=0.0.0.0` behind the host's
   normal reverse proxy / TLS terminator.
2. **Startup validation** — before binding, the server checks that the
   persona spec file exists and is non-empty, and that required key
   variables are present. On failure it exits with a one-line error
   naming the missing piece (never the key value).
3. **`/health` route** — handled before the API routes; returns
   `{"ok": true, "spec_loaded": true}` as JSON. It performs no model
   calls and touches no runtime state.
4. **`app/start.sh`** — `#!/bin/sh` wrapper: `exec python3 app/server.py`
   from the repo root, inheriting the environment. Documented in
   `app/README.md` under a new "Deploy it publicly" section.

## Non-goals

- No TLS in the server itself (the host's proxy terminates TLS).
- No multi-process scaling; one process, as today.
- No change to summon/argue/vote/reveal/scoreboard behavior.

## Verification

- Start with `OSTG_PORT=8791` locally; `curl /health` returns 200 JSON.
- Start with the spec path broken (env override or renamed file in a
  scratch copy); the server refuses to start and says why.
- Run one full séance locally and confirm verdicts, argument, vote, and
  scoreboard behave exactly as before the change.
