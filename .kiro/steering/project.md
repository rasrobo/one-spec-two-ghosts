# Project Steering — One Spec, Two Ghosts

<!-- DRAFT — prepared 2026-11-28 while the first Kiro CLI session awaits
     sign-in approval. To be finalized in-session with Kiro and then moved
     into the repo at .kiro/steering/project.md. -->

## What this project is

A Kiroween 2026 (Frankenstein category) entry: one Dagmas persona spec,
loaded verbatim as the system prompt for two different AI models, which
judge the same songs independently, argue when they split, and take the
visitor's deciding vote plus a blind "most Dagmas" vote.

## Non-negotiables

- **The spec is the product.** The persona lives in
  `.kiro/specs/dagmas-persona/spec.md` and is loaded **verbatim** at
  runtime by `app/server.py`. Behavior changes are made by editing the
  spec, never by special-casing behavior in code.
- **No API keys in the repo.** Model keys live in `./.env` (mode 600,
  gitignored) or the process environment. `.env.example` may name keys
  but must never contain values.
- **`.kiro` is always tracked.** Never add `.kiro` or its subfolders to
  `.gitignore` (Kiroween requirement; disqualification risk).
- **Verdict independence is structural.** Each ghost's first verdict is
  produced before it sees the other's. Do not reorder the summon flow so
  one ghost can anchor on the other.
- **UNSURE never becomes a cut.** Uncertainty routes a song to human
  review. This is spec law (see the persona spec, "Verdict discipline")
  and the server must preserve it.
- **Speaking order alternates** every séance, because the first speaker
  tends to win the blind vote. The fairness fix is structural, not
  promised.

## Stack and conventions

- The server is **stdlib-only Python** — no third-party dependencies.
  Keep it that way; a new dependency needs a written reason in the PR or
  commit message.
- Runtime state (scoreboard) lives under `app/data/` and is gitignored.
  `app/runs.jsonl` is the experiment's lab notebook and is tracked.
- Song audio (`app/songs/*.m4a`) is the author's music library, not
  source: gitignored, copied in locally, never committed.
- Port is configurable via `OSTG_PORT` (default 8790).

## How we work here

- Specs follow Kiro's flow: `requirements.md` (user stories + EARS
  acceptance criteria) → `design.md` → `tasks.md` (numbered checkboxes),
  one folder per feature under `.kiro/specs/`.
- A task is not done until its acceptance check has actually been run
  and the output seen — not assumed.
