# One Spec, Two Ghosts

One persona spec, two AI models, two ghosts named Dagmas. Summon both and play them the same song — when they disagree on the verdict, they argue it out and you cast the deciding vote.

**Status:** In development for Kiroween 2026 (Frankenstein category). Build week: Nov 28 – Dec 4, 2026.

## How it works

There is one Dagmas persona spec, kept in `.kiro/` in this repo. At séance time, that spec is loaded verbatim as the system prompt for two different AI models — same soul, two bodies. Both ghosts materialize side by side.

Play them the same song from the author's Song Selector catalog. Each ghost delivers an independent verdict, keep or cut, in character — neither sees the other's verdict first. When they agree, it's settled in seconds. When they disagree, they argue it out in character, and the visitor casts the deciding vote.

Before the models are revealed, visitors also vote on a quieter question: *which ghost was more Dagmas?* Those blind votes feed a live scoreboard, so the project keeps collecting data while it is being judged. Lines of the spec — smugness, mercy, roast cruelty — are exposed as dials: change the soul, re-summon, and watch which ghost bends and which one refuses.

## Pre-existing work

Dagmas, the persona and Discord bot, and the Song Selector app and its song catalog are the author's own pre-existing projects and predate this hackathon. The séance web app, the dual-model summoning, the argument choreography, the blind-vote scoreboard, and the Kiro spec in this repo were created during the Kiroween 2026 submission period.

## License

MIT — see [LICENSE](LICENSE).

## The séance app

The working séance lives in [`app/`](app/): a stdlib-only Python server that loads the
persona spec in [`.kiro/specs/dagmas-persona/spec.md`](.kiro/specs/dagmas-persona/spec.md)
verbatim as the system prompt for two different models, summons both ghosts over songs from
the author's Song Selector catalog, and runs the argument, the votes, and the blind-vote
scoreboard. See [`app/README.md`](app/README.md) to run it.
