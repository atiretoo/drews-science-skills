# ADR-0002: Separation of standards, rules, skills, templates, and decisions

## Metadata

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** 1 Scientist + Agents

## Context and Problem Statement

In the Phase 1 repos, what the agent should do, why, and how to do it were all mixed together. `.agents/rules/` held 3 shared rule files and 15 workflow skills, plus `AGENTS.md`, which had grown into a long file of project-specific dynamical rules. Two failure modes followed. First, rules were propagated without being implemented: `model-release-checklist.md` required a symbol registry that `cholesterol` never built. Second, the skill catalog was passive and under-used. In the transcripts, `using-science-superpowers.md` was read 8 times and `opencode_delegation.md` 11 times, while domain modeling skills (`tellurium`, `pkpd-modeling`, `uncertainty-and-units`, `sympy`) were each read only once. Agents only reached a skill when a short router pointed to it.

The question is how to split the central repository into layers so that each piece has one job and can be checked on its own.

## Decision Drivers

- Each artifact type has one job, so a reader knows where to look and where a change belongs.
- Hard guardrails must be seen at the start of every session, but the rest should be loaded on demand.
- Normative content must be separated from runbooks, so acceptance criteria are not buried inside procedure.
- Settled choices must stay recoverable, so future work does not re-litigate them without evidence.
- Keep the root small enough that agents actually read it.

## Considered Options

- **A. One monolithic `AGENTS.md`:** every rule, procedure, and rationale in one file.
- **B. Rules folder plus skills (status quo):** `.agents/rules/` and `.agents/skills/`, with no separate standards or decision log.
- **C. Five separated layers:** `standards/` (normative outcomes and rationale), `AGENTS.md` (routing and hard guardrails only), `skills/` (progressive-disclosure runbooks), `templates/` (instantiable artifacts), and `decisions/` (immutable MADR records).
- **D. Standards embedded in skills:** put each acceptance criterion inside the skill that uses it.

## Decision Outcome

Chosen option: "C. Five separated layers", because each layer answers a different question and can be checked independently. Option A makes the root unreadable and mixes normative rules with procedures. Option B is the status quo, which allowed rules to go unimplemented. Option D means a standard is only enforced when its skill is loaded, and it is then duplicated across skills. The layers are:

| Layer | Answers | Contents | Loading |
| :--- | :--- | :--- | :--- |
| `standards/` | What must be true, and why | Normative outcomes, rationale, acceptance criteria | Linked from `AGENTS.md` |
| `AGENTS.md` | Where do I start, and what must never happen | Routing table and hard guardrails (under 150 lines centrally, 40 to 60 lines per project) | Always loaded |
| `skills/` | How do I do this step | `<skill-name>/SKILL.md` plus `scripts/` and `references/` | Progressive disclosure: name and description first, body on use |
| `templates/` | What does a finished artifact look like | Project `AGENTS.md`, scenario YAML, preregistration, model card, atlas, contract | Copied and instantiated |
| `decisions/` | Why was this settled | MADR records, immutable once Accepted | Read on demand; superseded, never edited |

### Consequences

- Positive: A standard can be reviewed without reading procedure, and a skill can change without touching the criteria it satisfies.
- Positive: `AGENTS.md` stays small, which keeps the hard guardrails visible to every agent.
- Positive: Immutable ADRs preserve the reasoning behind choices such as the Stage-1 primary rule, so it is not re-argued from memory.
- Negative: There are more directories to keep consistent. A link-checker and a routing check are needed so that `AGENTS.md` does not point to missing or renamed files.
- Negative: Splitting content across layers means a single change can touch several of them. Reviewers must check the whole chain.
- Negative: Some guardrails have to be restated in `AGENTS.md` even though the full rule lives in `standards/`, which creates a risk of wording drift. Mitigation: `AGENTS.md` links to the standard, and the wording of each guardrail is kept to a single sentence.

## Evidence and Links

- `research/01-project-lessons-synthesis.md` §3 (Rule Activation Pattern) and §4 (Inventory of `.agents/` Skills & Rules).
- `research/01-project-lessons-synthesis.md` §2.D and §2.E (`model_symbols.csv` drift; render rules).
- `research/02-external-standards-and-gap-analysis.md` §3 (repository tree) and §4.B–D (standards, templates, and skills backlog).
- `cholesterol` commit `40a4f49` (rule introduced without implementation).
- Related: ADR-0001 (central repo and adapters), ADR-0003 (skill set), ADR-0004 (gate rules in `standards/`), ADR-0006 (documentation approach).
