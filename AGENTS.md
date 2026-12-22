# AGENTS.md

Router for AI agents working with `drews-science-skills` (format: https://agents.md). Read this file first, then open only the files the routing table points to. All paths in the routing table are relative to the `drews-science-skills` bundle root. Rules live in `standards/`, reasons in `decisions/`, runbooks in `skills/`, starter files in `templates/`.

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
5. **Unified `scenarios/` hierarchy:** `scenarios/provenance/` holds parameter/dataset provenance; `scenarios/<scenario_id>/scenario.yaml` references inputs and outputs by repo-relative path and SHA-256. A file path without a hash is not provenance.
6. **Zero hand-typed numbers in prose.** Every number in text, tables, or figures comes from a script or from a CSV that a script produced.
7. **Explicit units on every parameter, output column, and threshold**, for example `k_el [1/d]`. Dimensionless quantities use `[-]`.
8. **Exact scope language.** Write "no multistability observed across N starts over [a, b]", not "globally unique" or "globally stable", unless proven.
9. **Declare the equilibrium type:** fixed point, periodic orbit (with period and units), or stochastic stationary regime.
10. **Stop and ask the scientist** before adopting an unverified parameter value, a unit conversion, a dosing schedule, or an extrapolation beyond fitted bounds.
11. **Keep private data out of git.** Personal or clinical inputs are gitignored or encrypted. `data/raw/` is immutable. Tracked files contain no personal names, local paths, or identifiable records.
12. **Keep generated HTML untracked** (`*.html`, `*_files/`, `/_output/`, `_freeze/`). Render self-contained HTML alongside sources (`quarto render <file> --to html` with `embed-resources: true` and no `output-dir: _output`) and commit sources only.
13. **Verify before claiming.** Run the check and report its output. A check that was not run is reported as not run.

## Workflow

Question and Context of Use -> prior work and errata audit -> plan -> preregister and freeze (Mode 2) -> execute -> verify and sensitivity analysis -> agent red-team review -> report and archive.

## Agents

- Use smaller, cheaper models for literature search and exploration when the tool supports model routing.
- Subagents return evidence (file paths, command output), not conclusions.

## Routing table

| Task | Read |
| --- | --- |
| Frame a question, define Context of Use, choose Mode 1 or 2 | `standards/01-modeling-lifecycle.md` |
| Verification checks, dynamical analysis, sensitivity tiers, stochastic checks | `standards/02-verification-sensitivity-and-dynamical-analysis.md` |
| Parameter provenance, errata audit, calibration vs. validation | `standards/03-parameter-provenance-and-calibration.md` |
| Freezes, seeds, versioning, tags, runners, worktrees | `standards/04-reproducibility-and-versioning.md` |
| Symbol registry, Mermaid atlases, boundary-function narratives, Quarto hygiene | `standards/05-model-documentation-atlases-and-symbols.md` |
| Cross-model interface contracts | `standards/06-cross-model-interfaces.md` |
| Manuscripts, prose numbers, citations | `standards/07-academic-writing-and-manuscripts.md` |
| Science repo layout (`index.qmd`, `docs/decisions/`, `scenarios/`), migration | `standards/08-repository-structure-and-migration.md` |
| Why a choice was made | `decisions/` (MADR records: `0000` template, `0001`–`0007` Accepted) |
| Step-by-step runbooks & `dss` CLI (`verify-freeze`, `extract-narrative`, `check-symbols`, `export-symbols`, `check-domain-skills`, `extract-comments`) | `skills/<name>/SKILL.md` |
| Starter files: project `AGENTS.md`, `index.qmd`, `_quarto.yml`, `.gitignore`, YAML, prereg, card, atlas, contract, checklist | `templates/` |
| Domain tools: tellurium, pkpd-modeling, sympy, uncertainty-and-units | Not in this repo. Load on demand from a user-level skill set; see `adapters/`. |
| Background evidence & ODD-vs-Model-Card research | `research/01-project-lessons-synthesis.md`, `research/02-external-standards-and-gap-analysis.md`, `research/03-human-vs-machine-model-documentation.md` |
