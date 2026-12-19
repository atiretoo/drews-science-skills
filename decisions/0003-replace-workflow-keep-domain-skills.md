# ADR-0003: Replace vendored workflow skills and keep domain skills on demand

## Metadata

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** 1 Scientist + Agents

## Context and Problem Statement

Each Phase 1 repo carries a copy of K-Dense-AI's `science-superpowers` workflow, 15 skills in all, byte-identical across the three repos. Those skills were written for empirical hypothesis testing. Their central gate is "don't peek at the data", which does not fit mechanistic model construction. In `cholesterol`, `hpt-axis`, and `t2d-ir`, building an ODE system requires numerical exploration, unit reconciliation, and solver tuning before any confirmatory run. Meanwhile, `hpt-axis` `case01` bypassed `docs/science-superpowers/` entirely (commits `7c2fb35`, `7562f75`, `a5d2923`). The copied set also carries unrelated domain skills, `13c-metabolic-flux` and `cobrapy`, into repos that model neither metabolic fluxes nor genome-scale networks.

Domain skills that the projects actually use are `tellurium`, `pkpd-modeling`, `sympy`, and `uncertainty-and-units`, plus the Antigravity built-in science plugins.

The question is which workflow and domain skills to keep, which to replace, and which to remove.

## Decision Drivers

- Workflow skills must match the Mode 1 and Mode 2 split of ADR-0004 and cover continuous ODEs and discrete-time stochastic population and population-genetics models.
- Domain skills must be available on demand, without being copied into every repo.
- Remove skills that no project uses, to cut context noise and maintenance.
- Stay faithful to the upstream licence and provenance of anything kept.

## Considered Options

- **A. Keep the vendored copies:** status quo, all 15 workflow skills and all domain skills copied into each repo.
- **B. Replace the workflow, keep domain skills on demand, prune unused skills:** modeling-adapted workflow skills in the central `skills/`, domain skills reached through the registry or adapters, and `13c-metabolic-flux` and `cobrapy` removed.
- **C. Drop all upstream skills and write everything from scratch:** no external dependency, with a high authoring cost.
- **D. Keep the workflow unchanged and add a modeling overlay:** the empirical workflow stays, and modeling rules are layered on top.

## Decision Outcome

Chosen option: "B. Replace the workflow, keep domain skills on demand, prune unused skills", because the empirical workflow conflicts with the modeling gate (Option D would leave the conflict in place), and rewriting all skills from scratch (Option C) throws away useful domain knowledge that already works. Option A keeps the copy-paste problem from ADR-0001.

The decision has three parts:

1. **Replace the workflow.** The 15 `science-superpowers` workflow skills are replaced by modeling-adapted workflow skills in `skills/`. Each adapted skill names the mode it belongs to (Mode 1 or Mode 2, per ADR-0004).
2. **Keep domain skills available on demand.** `tellurium`, `pkpd-modeling`, `sympy`, and `uncertainty-and-units`, plus the Antigravity built-in science plugins, are reached through the registry or adapters. They are not copied into project repos.
3. **Prune.** `13c-metabolic-flux` and `cobrapy` are removed from the project repos and not carried into the central set.

### Consequences

- Positive: The workflow now matches how the projects actually work: exploratory construction, then confirmatory simulation.
- Positive: Domain skills stay current in one place, and projects no longer carry stale copies.
- Positive: Removing two unused domain skills reduces context noise for agents.
- Negative: Adapted workflow skills are a fork of upstream. Upstream fixes must be merged by hand, and the fork must record the upstream version it started from.
- Negative: Skills reached on demand depend on the registry or adapter being installed. A project without the adapter loses the domain skills.
- Negative: `clinical-trial-simulation` is flagged as unrelated bloat in `research/01-project-lessons-synthesis.md` §1, but it is not on this ADR's prune list. Its disposition is left open for a follow-up decision. The other K-Dense tooling skills (`pkpd-translation`, `quarto-authoring`, `bio-reporting-quarto-reports`) are likewise not decided here.

## Evidence and Links

- `research/01-project-lessons-synthesis.md` §1 (Executive Summary: irrelevant skill bloat), §2.A (Empirical gate misfit), and §3 (Rule Activation Pattern).
- `research/01-project-lessons-synthesis.md` §4 (Inventory of `.agents/` Skills & Rules, with the 15 methodology and 9 domain or tooling skills).
- `research/02-external-standards-and-gap-analysis.md` §1 (Gap Matrix: lifecycle stages 3 and 4) and §3, Key Architectural Policy 1.
- `hpt-axis` commits `7c2fb35`, `7562f75`, `a5d2923` (case study that bypassed the copied workflow).
- Related: ADR-0001 (central skills and adapters), ADR-0002 (skills layer), ADR-0004 (Mode 1 and Mode 2 split).
