# Public Deployment — Tasks

<!-- DRAFT — prepared 2026-11-28 while the first Kiro CLI session awaits
     sign-in approval. To be finalized in-session with Kiro and then moved
     into the repo at .kiro/specs/public-deployment/tasks.md. -->

- [ ] 1. Add `OSTG_HOST` bind-address configuration (default `127.0.0.1`)
  to `app/server.py`, alongside the existing `OSTG_PORT`.
  - _Requirements: 1.1, 1.2_
- [ ] 2. Add startup validation: persona spec present and non-empty,
  required API keys present; fail with a clear one-line error, never
  logging key values.
  - _Requirements: 1.3, 1.4, 4.2_
- [ ] 3. Add the `GET /health` endpoint returning ok + spec-loaded JSON,
  with no model calls.
  - _Requirements: 2.1, 2.2_
- [ ] 4. Add `app/start.sh` (one-command start) and a "Deploy it
  publicly" section in `app/README.md`.
  - _Requirements: 3.1, 3.2_
- [ ] 5. Verify: local start on an override port, `/health` 200,
  broken-spec startup refusal, and one full séance unchanged.
  - _Requirements: all_
- [ ] 6. Deploy to the chosen public host and record the public URL in
  the README and the Devpost "Try it out" links.
  - _Requirements: all_
