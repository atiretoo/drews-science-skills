# ADR-0004: Exploratory remediation vs. confirmatory gates

## Metadata

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** 1 Scientist + Agents

## Context and Problem Statement

Phase 1 showed that one gate cannot serve both model construction and confirmatory testing.

- **The empirical gate does not fit construction.** Building a mechanistic model needs numerical exploration, parameter-unit reconciliation, and solver tuning before a confirmatory run exists. `cholesterol`, `hpt-axis`, and `t2d-ir` all did this informally.
- **Remediation was labelled as confirmation.** In `cholesterol`, Stage 1 (`923ba43`) scored 2 of 4. Commit `64c8d28` redefined criterion 1 and extended the horizon to 6,500 d. The resulting Stage 2 (`4797b36`) reported 4 of 4 PASS as the headline. In `t2d-ir`, 9 preregistered versions (`v0.1.0` to `v0.4.2`) produced 3 passes (`v0.1.1`, `v0.3.1`, `v0.4.2`), and every remediation was tested on the same Group B data that had driven the failure diagnosis.
- **The freeze covered the document, not the code.** `hpt-axis` `prereg.sh` checks the prereg `.md`, the listed raw-data hashes, and `results/` chronology, but not `src/`. `src/` was edited after freezes in `hpt-axis` inv2 (`d56ddaa`), inv3 (`e1d0de7`, `883422e`, `d327047`), and `cholesterol` v0.4.2 (`592b495`). In `592b495`, `stability_confirmatory_summary.csv` and `lpa_confirmatory_summary.csv` flipped from TRUE to FALSE with no doc update.
- **Plan, preregistration, and code drifted apart.** `hpt-axis` inv3 had `P_mass_0 = 0.068` in the plan and `0.094` in the prereg. `t2d-ir` `v0.3.0` disagreed on `crit4` and `G_glp_th`. `cholesterol` v0.4.1 preregistered `P=28` while `9e2bf9a` already had `P=30`.
- **Calibration was reported as validation.** In `hpt-axis` `manuscript/manuscript.qmd`, three seasonal amplitudes (`0.03 / 0.08 / 0.01`) were calibrated against the athyreotic seasonal cohort, and the same comparison was then reported as validation (94.5–100% TIR).
- **The existing script is bash-only.** `prereg.sh` needed Git Bash path normalization (`a9ebfbc`) and fails under Windows PowerShell 5.1.

## Decision Drivers

- Forking paths must be visible and countable, so a verdict can be trusted.
- Freezes must cover everything that determines the result: code, scenario YAML, seeds, and hashed input CSVs.
- The gate must run the same on Windows, macOS, and Linux.
- Remediation is legitimate work and must not be forbidden, only labelled honestly.
- Calibration and validation must use disjoint data.
- Operating model is 1 Scientist + Agents. Checks must be automated and must not need a second human.

## Considered Options

- **A. Status quo:** one preregistration gate, document-only freeze in `prereg.sh`, free relabelling of remediations.
- **B. Drop preregistration for modeling work:** treat all work as exploratory.
- **C. Two modes with a Python verifier and labelled remediation:** Mode 1 (Exploratory / Model Construction) and Mode 2 (Confirmatory Simulation). Mode 2 freezes code SHA, scenario YAML, seeds, and SHA-256 CSVs, checked by a cross-platform Python verifier. Stage-1 is the primary verdict. Remediations are labelled `exploratory-remediation` or `confirmatory-fresh-data`, and calibration and validation are split.
- **D. Manual discipline without tooling:** rely on each agent and scientist to follow the rules.

## Decision Outcome

Chosen option: "C. Two modes with a Python verifier and labelled remediation", because it is the only option that makes the forking-path problem visible, enforces freezes that cover the code, and runs on every platform. Option D is what produced the Phase 1 drift. Option B would discard the discipline that worked in `hpt-axis` inv1 to inv3 and in all nine `t2d-ir` versions, which kept a strict freeze, stamp, results commit order and reported real falsifications.

### Mode 1: Exploratory / Model Construction

- Scope and intent are logged in a dated note, not as a verdict.
- Unit tests and reproduction tests are required. Solver-tolerance and parameter-unit checks are allowed.
- Nothing produced in Mode 1 may be reported as a confirmatory result.

### Mode 2: Confirmatory Simulation

- Before any confirmatory run, a preregistration is committed and frozen together with:
  - the code commit or tag SHA,
  - the scenario YAML (see ADR-0005),
  - the random seeds and stream layout,
  - SHA-256 hashes of every input CSV.
- `skills/mechanistic-prereg-and-freeze/scripts/verify_freeze.py` (Python, cross-platform) verifies all of the above before a verdict is written. It replaces `prereg.sh`. Verification fails if `src/` or a frozen YAML or CSV changes after the freeze. Any change requires a new version and a new freeze.
- Criteria tables, symbol counts, and parameter tables are generated from one source. They are not copied by hand between plan, prereg, and manuscript.

### Verdict Rules

- **Stage-1 primary verdict.** The first pre-registered verdict on a benchmark is the primary verdict. It stands even if later stages pass.
- **`exploratory-remediation`.** Any change to a metric, horizon, threshold, or protocol after a failure, tested on the data that produced the failure. Results are reported as exploratory and cannot be headlined as confirmatory.
- **`confirmatory-fresh-data`.** A remediation tested on a held-out benchmark that was not used to diagnose the failure. Only this label allows a confirmatory PASS.
- **Prior Outcome & Deviation section.** Mandatory in every preregistration and report that follows a failed verdict. It records the prior outcome and every change since, with the reason.

### Calibration vs. Validation Split

- Any parameter fitted to a dataset `D` is calibrated on `D`. It is in-sample.
- A validation claim requires a dataset that was disjoint from calibration. Reusing `D` is reported as calibration only.

### Consequences

- Positive: Forking paths are visible in the record, and a PASS means what it says.
- Positive: A freeze covers code, configs, seeds, and data, so a confirmatory result can be reproduced from the commit.
- Positive: The Python verifier runs the same on Windows PowerShell 5.1, macOS, and Linux.
- Negative: Mode 2 is more ceremony. Each confirmatory run needs a freeze and a verifier pass.
- Negative: `confirmatory-fresh-data` needs held-out data, which may not exist. When it does not, results stay exploratory, and this has to be stated plainly.
- Negative: The verifier and its tests are new code to maintain, and it must be kept in step with the freeze rules.
- Negative: Requiring a mode label at the start of each piece of work adds a small amount of friction for agents.

## Evidence and Links

- `research/01-project-lessons-synthesis.md` §2.A (Methodology & Epistemic Gates), in particular the rows on freeze-first chronology, the empirical gate, remediation labelling, calibration as validation, the freeze covering only the document, and plan–prereg–code drift.
- `research/01-project-lessons-synthesis.md` §2.B (Dynamical rigour: `t2d-ir` Stage-2 preregistrations dropped the 1st/2nd-order sensitivity checks mandated by `AGENTS.md`).
- `research/01-project-lessons-synthesis.md` §2.D (Windows and PowerShell portability).
- `research/02-external-standards-and-gap-analysis.md` §2 (ASME V&V 40 and FDA MIDD: verification vs. validation, tiered rigour) and §4.D (`mechanistic-prereg-and-freeze` skill).
- `cholesterol` commits `923ba43`, `64c8d28`, `4797b36`, `592b495`, `9e2bf9a`.
- `hpt-axis` commits `973205d`, `b2594e5`, `d56ddaa`, `e1d0de7`, `883422e`, `d327047`, `a9ebfbc`; file `manuscript/manuscript.qmd`.
- `t2d-ir` nine preregistered versions `v0.1.0` to `v0.4.2`.
- Related: ADR-0001 (adapter scripts), ADR-0003 (workflow skills), ADR-0005 (scenario YAML and hashed CSVs), ADR-0006 (documentation).
