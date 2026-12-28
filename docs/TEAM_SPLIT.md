# Team ownership and release handoffs

[AGENTS.md](../AGENTS.md) defines ownership. Follow the [four-person sprint plan](../FINAL_SPRINT_PLAN.md) for the remaining work and the [captain’s checklist](CAPTAIN_HANDOFF.md) for the 21:25 decision.

| Member | Exclusive scope | Handoff |
|---|---|---|
| **M1 · Captain** | Project documentation, `docs/**`, `.agents/skills/**`, `.claude/skills/**`, `.github/**` | Decision log, selection rule, verified fallback and chosen revision |
| **M2 · Co-lead** | `tools/{bench,stress_gen,pack}.py`, `synthetic_scenarios/{synthetic,adversarial}/**`, `scripts/**`, `.githooks/pre-push`, `.gitignore`, `.editorconfig` | Scenario manifest, incident checks and verified package |
| **M3 · Controller** | `submissions/team_bot.py` | One deterministic, self-contained Python controller and fixed candidate hashes |
| **M4 · Independent evaluation** | `tools/{sweep,visualize}.py`, `runs/**` | Matched reports, seven-map groups, worst losses and QA assets |

Keep `skyfleet/**`, `scenarios/**`, `run.py`, `bot.py` and `viewer/**` read-only. Request changes from the file owner with a reproducer and expected outcome. Use a distinct benchmark tag and an explicit sweep output directory for each experiment. Preserve existing reports and keep blind cases separate.

## AI tool pairing

| AI Tool | Entry Point | Best Used For | Commit Prefix |
|---|---|---|---|
| **Antigravity / Gemini** | `AGENTS.md` + `.agents/skills/` | `/hackathon-kickoff`, spec synthesis, visual replay design, adversarial fuzzing ideas, storyboard clarity | `[Gemini]` |
| **Claude Code** | `CLAUDE.md` + `.claude/skills/` | Controller review, `/verify`, root-cause debugging | `[Claude]` |
| **Codex / ChatGPT** | `.github/copilot-instructions.md` + `AGENTS.md` + `.agents/skills/` | Isolated algorithm helpers, edge-case generators, unit tests (`tdd`), English video script polish | `[Codex]` / `[ChatGPT]` |

**Mandatory comprehension rule:** Before keeping AI-written code, a human owner must be able to explain (1) the invariant it relies on, (2) why it beats the simpler alternative, and (3) its worst-case failure mode.
