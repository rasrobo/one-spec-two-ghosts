# Public Deployment — Requirements

<!-- DRAFT — prepared 2026-11-28 while the first Kiro CLI session awaits
     sign-in approval. To be finalized in-session with Kiro and then moved
     into the repo at .kiro/specs/public-deployment/requirements.md. -->

## Introduction

The séance app (`app/server.py`) currently runs only on the author's
hub, bound to localhost. Judges and visitors need a public URL. This
feature makes the app deployable on a public host without changing what
the app is: a stdlib-only Python server that loads the Dagmas persona
spec verbatim and runs the séance.

## Glossary

- **Seance_Server**: the stdlib-only Python application in `app/server.py`.
- **Operator**: the person deploying and running the server.
- **Visitor**: a member of the public using the séance page.

## Requirements

### Requirement 1: Environment-driven configuration

**User story:** As the Operator, I want all deployment settings (bind
address, port, API keys) to come from the environment, so that I can
deploy without editing code or committing secrets.

#### Acceptance Criteria

1. THE Seance_Server SHALL read its bind address from `OSTG_HOST`,
   defaulting to `127.0.0.1`.
2. THE Seance_Server SHALL read its port from `OSTG_PORT`, defaulting
   to `8790`.
3. THE Seance_Server SHALL read model API keys only from the process
   environment or `./.env`, and SHALL refuse to start with a clear error
   if a required key is missing.
4. THE Seance_Server SHALL never log API key values.

### Requirement 2: Health endpoint

**User story:** As the Operator, I want a health endpoint, so that a
host or uptime check can confirm the séance is alive without playing a
song.

#### Acceptance Criteria

1. WHEN a client requests `GET /health`, THE Seance_Server SHALL respond
   `200` with a small JSON body reporting ok status and whether the
   persona spec loaded.
2. THE Seance_Server SHALL answer `/health` without calling any model
   API.

### Requirement 3: One-command start

**User story:** As the Operator, I want a single documented start
command, so that deploying is copying the repo and running one script.

#### Acceptance Criteria

1. THE repo SHALL provide `app/start.sh` that starts the server using
   the environment configuration from Requirement 1.
2. THE app README SHALL document the public-deployment path (host, port,
   keys, start command) in one short section.

### Requirement 4: Public-safety defaults

**User story:** As the Operator, I want the public instance to be safe
to leave running during judging, so that visitors can vote and watch
without breaking the experiment's data.

#### Acceptance Criteria

1. THE Seance_Server SHALL keep runtime state (scoreboard) under
   `app/data/`, unchanged from the local version.
2. WHEN the persona spec file is missing or unreadable, THE
   Seance_Server SHALL fail loudly at startup rather than summoning a
   ghost with an empty soul.
