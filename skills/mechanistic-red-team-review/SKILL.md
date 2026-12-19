---
name: mechanistic-red-team-review
description: Run a fresh-context adversarial red-team review of a frozen mechanistic ODE or discrete-time stochastic model and the claims built on it. Checks post-freeze src drift, calibration-as-validation leakage, Stage-1 versus remediation framing, prose-versus-CSV/JSON number parity, solver tolerance floors and Monte Carlo convergence, boundary-function narrative parity, and scope language. Archives a timestamped report with findings F-01 onward, each with a disposition, under reviews/red-team/. Use before any Risk Tier 2 or 3 freeze, report, or manuscript is treated as final.
metadata:
  version: "0.1.0"
---

# Mechanistic Red-Team Review

Implements the adversarial layer of the **1 Scientist + Agents** operating model. A reviewer that did not write the model tries to break the frozen claims, and the result is archived in the repository.

Governing rules: Standard 01 AC-01.5, AC-01.6, AC-01.7, AC-01.9, AC-01.11, AC-01.14; Standard 02 AC-02.4, AC-02.12, AC-02.18, AC-02.21 to AC-02.23, AC-02.30; Standard 05 AC-05.8, AC-05.9, AC-05.25; Standard 07 AC-07.1, AC-07.3, AC-07.4, AC-07.26.

## When to use

- Before a Risk Tier 2 or 3 freeze is treated as final (Standard 01 AC-01.14).
- Before a report or manuscript that quotes frozen results is sent (Standard 07 AC-07.26).
- Before a release tag that documents results is cut (Standard 05 AC-05.25).

Do not use this skill to build or tune a model (Mode 1 work), to draft manuscript prose (use `academic-manuscript-authoring-and-qa`), or to audit references (delegate to the built-in `citation_checker`).

## Operating rules

1. **Independence.** The reviewer runs in a fresh session or subagent that did not author the model code or the text. Give it only the frozen artifact paths and commit SHAs, the source documents, and this checklist. Do not forward the builder's transcript, plans, or earlier self-review. Author-run review is self-certifying and does not count.
2. **Read-only reviewer.** The reviewer does not edit `src/`, scenarios, results, or prose. Its only write is the report file in `reviews/red-team/`. Any fix is made by the builder in a new commit, and a fix to a frozen artifact means a new version, a new freeze, and a new verdict (AGENTS.md guardrail 4).
3. **Evidence, not conclusions.** Every finding cites a path, line or symbol, command, and the command's output. A check that was not run is recorded as `not run`, never as `pass`.
4. **Dispositions.** Each finding ends as exactly one of `fixed` (with commit SHA), `accepted-with-reason` (with the reason; domain assumptions also need the scientist's written sign-off, AC-01.13), or `deferred-exploratory` (the affected claim keeps an exploratory label).
5. **Never overwrite a review.** Each run creates a new file. Earlier reviews stay as they are.

## Step 1: Collect inputs

Record these in the report header before any check runs:

- Risk tier and Context of Use reference.
- Freeze tag, freeze commit SHA (40 hex), and code commit SHA.
- Scenario YAML path and its SHA-256.
- Every referenced results CSV or JSON path and its SHA-256.
- Source documents under review (`.qmd` files, `model_doc.yaml`, `model_symbols.csv`).
- Dataset ledger (Standard 03), preregistration, and any Prior Outcome & Deviation section.

Compute hashes with `sha256sum` or, on Windows, `Get-FileHash -Algorithm SHA256`. Use only read-only commands (`git diff`, `git rev-parse`, `git log`, `grep`, hash tools).

## Step 2: Run the eight checks

Each check gets a status (`pass`, `fail`, or `not run`) and evidence. A failing check produces one or more findings (Step 3).

### R1: Post-freeze `src/` drift (AC-01.5, Standard 04 AC-04.4)

- Confirm the freeze SHA is an ancestor of the review commit.
- List the frozen paths from the freeze manifest and run `git diff --quiet <freeze SHA> HEAD -- <frozen paths>`. Exit code 0 means no drift.
- Recompute SHA-256 for each frozen file and compare with the manifest.
- Check that the code SHA in each result file and in the manuscript header matches the frozen code commit.
- Any drift is a finding. It is not fixed by editing the frozen file. Use the version, freeze, and verdict route in guardrail 4.

### R2: Calibration-as-validation leakage (AC-01.10, AC-01.11, AC-01.12)

- For every claim that uses the words "validated", "validation", "out-of-sample", or "held-out", locate the dataset it cites.
- Look up the dataset in the ledger. It must have `role: validation`, `status: available`, and an empty `consumed_by` list for that QoI at freeze time.
- Confirm that no dataset used for calibration, or used to diagnose a failed criterion, appears as validation for the same QoI.
- Confirm that every fitted parameter is reported as an in-sample calibration fit, with its dataset named, in the same table or figure as any related validation result.

Failure pattern to test for: parameters fitted to a cohort and then the same cohort reported as validation.

### R3: Stage-1 versus remediation framing (AC-01.6, AC-01.7, AC-01.9)

- Confirm the Stage-1 verdict is the headline, and that later runs appear in the same table with their labels.
- For each change to a criterion, threshold, horizon, parameter, dataset, or code after a failed verdict, confirm it appears in the deviation table with old value, new value, triggering diagnosis, commit SHA, and expected verdict impact.
- Any run with at least one deviation must be labelled `exploratory-remediation`, whether or not it passes.
- Confirm the Prior Outcome & Deviation section has all three parts: the prior-runs table, the deviation table, and the list of datasets consumed for the COU.
- Confirm no best-of-several remediated run is presented as the headline.

### R4: Prose-versus-data number parity (AC-07.1, AC-07.3, AC-07.4, AC-07.5)

- Extract every numeric token in prose, tables, captions, figure labels, and alt text in the source documents. Exclude code chunks and inline expressions.
- Each remaining token must be a permitted structural literal: a Quarto label number, a bibliographic year or volume, or a constant the text declares as dimensionless. Every other literal is a finding.
- For each rendered value, locate the source CSV or JSON value at the frozen tag and compare it at the same rounding. A mismatch is a finding.
- Confirm captions and alt text use the same values as the body.
- Confirm each generated table note states the source path and SHA-256.
- Confirm no verdict is typed by hand. The verdict table must match the generated result file (AC-01.5).

### R5: Solver tolerance floors (AC-02.2, AC-02.4, AC-02.5, AC-02.10)

- Confirm a tolerance sweep at fixed horizon and initial conditions exists for `rtol` in {1e-6, 1e-8, 1e-10, 1e-12}, with per-state `atol`. The QoI change between the two tightest settings must be smaller than the COU acceptable error.
- Confirm no horizon change was used to resolve a tolerance failure. Compare the horizon in the sweep with the horizon in the frozen scenario.
- Search right-hand-side code for hidden clamps (`max(`, `clip(`, `pmax(`) and check each against AC-02.2. A clamp that changes results must be logged, and the conservation check must be re-run without it.
- Confirm finite-difference steps are reported and that two steps differing by at least 10x agree within tolerance.
- Confirm `cond(J)` is reported at each reported equilibrium and that flagged points are not used as headline results without a note.

### R6: Stochastic Monte Carlo convergence (AC-02.18, AC-02.20 to AC-02.24)

- Confirm each proportion and mean has its Monte Carlo SE, and that the replicate count `R` meets the half-width target for the reported precision.
- Confirm the seed convention: a recorded root seed, independent child streams (`SeedSequence.spawn` in Python, `L'Ecuyer-CMRG` with `nextRNGStream` in R), and bitwise reproduction on the same platform.
- Confirm the deterministic-limit check: the stochastic mean converges to the deterministic result within MC SE at each reported time.
- Confirm analytic special-case tests exist for the model's regime.
- Confirm absorbed and censored counts are reported. Censored replicates must not be counted as survivors without a stated convention.
- Confirm any "stationary" claim has a convergence diagnostic and a burn-in length. Otherwise it is a transient and must be labelled with its time index.
- Confirm any deterministic stand-in reports the Jensen gap with MC SE.

### R7: Boundary-function narrative parity (Standard 05 AC-05.8, AC-05.9, AC-05.10)

- For each boundary function referenced in `model_doc.yaml` (role `driver`, `ode_rhs`, or `step_kernel`), compare the extracted narrative with the code. Check the equations or update order, units of each term, discrete schedule steps, draw order, and absorbing states.
- Confirm every numeric literal in a narrative matches a registry value with the same units, or is declared `kind: structural`.
- Confirm every guard, clamp, or domain restriction that changes results is named in the boundary docstring.
- Confirm no helper or utility function is narrated.
- Compare the manuscript's mechanism prose with the narrative. Prose that describes a boundary function in its own words, without extraction, is a finding because it will drift.
- Confirm state, parameter, and equation counts in the prose equal the counts from `src/` declarations and `model_doc.yaml` (Standard 07 AC-07.9).

### R8: Scope language and mandated metrics (AC-02.7, AC-02.9, AC-02.11, AC-02.12, AC-02.30)

- Search source documents for `globally unique`, `globally monostable`, `globally stable`, and `unique attractor`. Each hit is a finding unless the document states a proof.
- Confirm each equilibrium object is declared as `fixed_point`, `periodic_orbit(T)` with units, or `none (transient only)`.
- For any periodic orbit, confirm shooting closure, monodromy multipliers, and the trivial-multiplier treatment for autonomous flows.
- Confirm the number of starts, sampling scheme, and continuation range with units are reported.
- Confirm every sensitivity or dynamical metric mandated by `AGENTS.md` or the standards appears in the preregistered criteria. A metric dropped between versions is a deviation under R3.

## Step 3: Record findings

- Number findings `F-01`, `F-02`, and so on, in order of discovery within the report. IDs are unique within one report.
- Each finding names its check (`R1` to `R8`), the file and location, what is wrong, the severity (`blocking` for any Mode 2 label or claim, `major`, or `minor`), and the disposition.
- A finding that the builder fixes is re-checked by the reviewer, and the re-check result is written into the same report as a new row. Do not edit the original row.

## Step 4: Write the report

Create one file: `reviews/red-team/<UTC timestamp YYYYMMDDTHHMMSSZ>_<freeze-tag>_<freeze-sha7>.md`. Use the freeze tag and the first seven characters of the freeze SHA. Use the release version in place of the freeze tag where the review covers a release (Standard 05 AC-05.25). If the directory does not exist, create it.

Use this layout:

```markdown
# Red-team review: <freeze tag>

- Review timestamp (UTC): <YYYYMMDDTHHMMSSZ>
- Reviewer: fresh session, model ID <id>, no builder transcript supplied
- Risk tier and COU: <ref>
- Freeze tag / freeze SHA: <tag> / <40-hex>
- Code SHA reviewed: <40-hex>
- Scenario YAML SHA-256: <hash>
- Results and source hashes: <path> <SHA-256> (one line each)

## Check results

| Check | Area | Status | Evidence |
| :--- | :--- | :--- | :--- |
| R1 | Post-freeze src drift | pass / fail / not run | <command and output> |
| R2 | Calibration-as-validation leakage | ... | ... |
| R3 | Stage-1 vs remediation framing | ... | ... |
| R4 | Prose vs data parity | ... | ... |
| R5 | Solver tolerance floors | ... | ... |
| R6 | Stochastic MC convergence | ... | ... |
| R7 | Boundary-function narrative parity | ... | ... |
| R8 | Scope language and mandated metrics | ... | ... |

## Findings

| ID | Check | Location | Finding | Severity | Disposition | Commit or reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| F-01 | R1 | <path:line or symbol> | <what is wrong> | blocking | fixed | <SHA> |

## Re-checks

<Reviewer re-check of each fixed finding, appended as new rows; original rows unchanged.>

## Sign-off

- Domain-assumption findings accepted with reason: <list> (scientist sign-off commit: <SHA>)
- Labels after review: <per result file>
```

Do not write a verdict such as "approved" in the report. The report records findings and dispositions. The scientist decides whether the claims stand.

## Step 5: Verify the archive

- Confirm the report file exists and that it contains a row for every check R1 to R8.
- Confirm every finding has an ID and one of the three dispositions.
- Confirm no earlier file in `reviews/red-team/` was modified. Use `git status` and `git diff --stat`, which should show only the new file.
- Confirm the report contains no personal names, no absolute home-directory paths, and no individual-level records (Standard 04 AC-04.25).
- Confirm the file is not stored under `references/` (Standard 03 AC-03.3).

Report the output of each command. A check that was not run is listed as `not run` in the report and in the handoff message.
