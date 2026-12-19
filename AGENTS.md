# AGENTS.md

Router for AI agents working in drews-science-skills (format: https://agents.md). Read this file first, then open only the files the routing table points to. Rules live in `standards/`, reasons in `decisions/`, runbooks in `skills/`, starter files in `templates/`.

## Operating model

**1 Scientist + Agents.** The scientist owns the question, the domain assumptions, and final sign-off. Agents frame, build, verify, red-team, and document. A second human reviewer is welcome when available, but never gates a merge, a verdict, or a release. Rigor comes from automated checks, adversarial agent review, and explicit domain-assumption checkpoints.

## Scope

Continuous-time ODE models; discrete-time stochastic population and population-genetics models; PK/PD and physiological systems; academic writing about them.

## Hard guardrails

1. **Declare the mode before work starts.**
   - **Mode 1 (Exploratory / Construction):** building models, reconciling units, tuning solvers, debugging. Log the scope. Outputs are hypotheses, not evidence.
   - **Mode 2 (Confirmatory):** requires a frozen code commit SHA, one YAML per modeling scenario, fixed RNG seeds, and SHA-256 hashes of every referenced CSV. Freeze before running. Verdicts go in new files; earlier verdicts are never overwritten.
2. **Calibration is not validation.** A parameter tuned on dataset D is calibrated on D. Never report calibration results, or `exploratory-remediation` results, as held-out validation. Validation requires data not used for calibration or diagnosis.
3. **Stage-1 is the primary verdict** unless a fresh held-out set was used. Any post-failure change to a metric, threshold, horizon, or protocol goes in a `Prior Outcome & Deviation` section.
4. **Never silently edit `src/` under a frozen verdict.** A change means a new version, a new freeze, and a new verdict.
5. **One YAML per modeling scenario**, referencing inputs and outputs by path and SHA-256. A file path without a hash is not provenance.
6. **Zero hand-typed numbers in prose.** Every number in text, tables, or figures comes from a script or from a CSV that a script produced.
7. **Explicit units on every parameter, output column, and threshold**, for example `k_el [1/d]`. Dimensionless quantities use `[-]`.
8. **Exact scope language.** Write "no multistability observed across N starts over [a, b]", not "globally unique" or "globally stable", unless proven.
9. **Declare the equilibrium type:** fixed point, periodic orbit (with period and units), or stochastic stationary regime.
10. **Stop and ask the scientist** before adopting an unverified parameter value, a unit conversion, a dosing schedule, or an extrapolation beyond fitted bounds.
11. **Keep private data out of git.** Personal or clinical inputs are gitignored or encrypted. `data/raw/` is immutable. Tracked files contain no personal names, local paths, or identifiable records.
12. **Keep generated HTML untracked** (`*.html`, `/_output/`, `_freeze/`). Render with `quarto render <file> --to html` and commit sources only.
13. **Verify before claiming.** Run the check and report its output. A check that was not run is reported as not run.

## Workflow

Question and Context of Use -> prior work and errata audit -> plan -> preregister and freeze (Mode 2) -> execute -> verify and sensitivity analysis -> agent red-team review -> report and archive.

## Agents

- Use smaller, cheaper models for literature search and exploration when the tool supports model routing.
- Subagents return evidence (file paths, command output), not conclusions.

## Routing table

Items marked "planned" are not yet in the repository. Until they exist, follow the guardrails above.

| Task | Read |
| --- | --- |
| Frame a question, define Context of Use, choose Mode 1 or 2 | `standards/01-modeling-lifecycle.md` (planned, Phase 3B/4) |
| Verification checks, dynamical analysis, sensitivity tiers, stochastic checks | `standards/02-verification-sensitivity-and-dynamical-analysis.md` (planned, Phase 3B/4) |
| Parameter provenance, errata audit, calibration vs. validation | `standards/03-parameter-provenance-and-calibration.md` (planned, Phase 3B/4) |
| Freezes, seeds, versioning, tags, runners, worktrees | `standards/04-reproducibility-and-versioning.md` (planned, Phase 3B/4) |
| Symbol registry, Mermaid atlases, model docs, Quarto hygiene | `standards/05-model-documentation-atlases-and-symbols.md` (planned, Phase 3B/4) |
| Cross-model interface contracts | `standards/06-cross-model-interfaces.md` (planned, Phase 3B/4) |
| Manuscripts, prose numbers, citations | `standards/07-academic-writing-and-manuscripts.md` (planned, Phase 3B/4) |
| Why a choice was made | `decisions/` (MADR records, planned, Phase 3B/4) |
| Step-by-step runbooks | `skills/<name>/SKILL.md` (planned, Phase 3B/4) |
| Starter files: project AGENTS.md, scenario YAML, preregistration, model card, atlas, interface contract, manuscript checklist | `templates/` (planned, Phase 3B/4) |
| Domain tools: tellurium, pkpd-modeling, sympy, uncertainty-and-units | Not in this repo. Load on demand from a user-level skill set; see `adapters/`. |
| Background evidence for this design | `research/01-project-lessons-synthesis.md`, `research/02-external-standards-and-gap-analysis.md` |
