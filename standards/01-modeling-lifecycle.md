---
id: standard-01
title: Modeling Lifecycle, Context of Use & Confirmatory Gates
status: draft
version: 0.1.0
applies_to: [ode-models, discrete-time-stochastic-models, population-genetics-models, pkpd-physiological-models, manuscripts-and-reports]
related_adrs: [ADR-0002, ADR-0004]
---

# Standard 01: Modeling Lifecycle, Context of Use & Confirmatory Gates

## 1. Purpose & Scope

This standard defines the path every simulation study follows from question to reported claim. It specifies how the **Context of Use (COU)** sets the required rigor, which of two working modes a piece of work is in, which label a result may carry, and who or what performs each check.

**In scope:** continuous-time ODE models (PK/PD, physiological, endocrine, metabolic), discrete-time stochastic population and population-genetics models, and the manuscripts and reports that present them.

**Out of scope (defined elsewhere):** numerical verification and sensitivity methods (Standard 02), parameter provenance and the calibration/validation dataset ledger (Standard 03), freeze and versioning mechanics (Standard 04).

Normative keywords follow RFC 2119: **MUST**, **SHOULD**, **MAY**.

**Definitions**

- **Context of Use (COU):** a written statement of the question the model answers, the decision or inference it supports, the quantities of interest (QoIs) with units, the population or regime, and the acceptable error for each QoI.
- **Mode 1 (Exploratory / Model Construction):** work that builds, tunes, or debugs a model and may look at data for that purpose.
- **Mode 2 (Confirmatory Simulation):** work that evaluates a frozen model against pre-specified criteria.
- **Stage-1:** the first frozen Mode 2 run that evaluates the full criteria set for a COU. Its verdict is primary.
- **Calibration:** using data to set, fit, select, or tune any parameter, prior, tolerance, horizon, criterion, or structural choice.
- **Validation:** comparing the frozen model against data that played no role in calibration or failure diagnosis.
- **Consumed dataset:** a dataset that was examined to diagnose a failed criterion. It can no longer serve as validation data for that COU.

## 2. Desired Outcomes

- **O1.** Every study has a COU before its first model code. The COU sets the risk tier, and the risk tier sets the required gates.
- **O2.** Exploration is unconstrained but visibly labelled. Confirmatory claims are credible because their artifacts were frozen before the result existed.
- **O3.** A failed confirmatory verdict is never silently replaced. Any later success is labelled as what it is.
- **O4.** No calibration fit is reported as validation.
- **O5.** The scientist's attention goes to domain assumptions. Routine checks are automated, and adversarial review is performed by a separate agent session and archived in the repository.

## 3. Rationale & Project Evidence

### 3.1 Context of Use and risk tiering

Rigor should scale with what a result is used for. Erdemir et al. (2020, *Ten Simple Rules for Credible M&S in Healthcare*) and ASME V&V 40 both begin from the COU for this reason. The project evidence shows the cost of skipping it:

- In the thyroid-axis work, an agent introduced continuous levothyroxine (LT4) dosing (`143.24 mcg/day`). A domain-expert review in the mined transcripts replaced it with discrete tablet steps (`12.5` / `25 mcg`) and one-rung titration. Dosing-adjacent outputs are translational and need the highest tier.
- `hpt-axis` makes translational claims (`manuscript/manuscript.qmd`). `cholesterol` makes mechanistic claims about equilibria. Both use ODEs, but they need different verification depth.

This standard therefore defines three risk tiers:

| Risk tier | Typical use | Minimum gates |
| :--- | :--- | :--- |
| **Risk Tier 1: Exploratory** | Hypothesis generation; no quantitative claim leaves the working tree | Mode 1 exploration log; unit and parity tests |
| **Risk Tier 2: Internal claim** | Quantitative statements in a report, manuscript, or cross-model coupling | Mode 2 freeze and runner; Standard 02 verification; Stage-1 verdict; archived red-team review |
| **Risk Tier 3: Decision-relevant / translational** | Dosing, clinical interpretation, forcing schedules, or any output used to justify an action | All Tier 2 gates; fresh validation dataset; Standard 02 sensitivity on decision QoIs; domain checkpoint before freeze and before publication |

*Naming note:* "Risk Tier" (1 to 3) is distinct from the sensitivity hierarchy "Tier 0 to Tier 3" in Standard 02. Do not shorten either without its prefix.

### 3.2 One scientist with agents

The operating model is one scientist plus agents. A second human reviewer is welcome but never required. This standard adds no committee sign-off. Evidence that the agent layer catches real defects:

- `cholesterol` red-team review (commit `21b457e`) fixed hand-typed Jensen γ values, an `HFC` state classification, and symbol names.
- User review of notation and units caught issues the agents had missed (synthesis §3).

Evidence that the layer is not yet disciplined enough:

- `cholesterol` red-team findings (F-01 to F-08) were not archived in the repository, so their dispositions cannot be audited.
- Agents often wrote a model and then "reviewed" it in the same context. Adversarial review must happen in a fresh session that does not share the builder's reasoning.

Three layers replace a committee:

1. **Automated checks:** verifier scripts (Standard 04), verification gates (Standard 02), unit tests, and parity canaries. A failing automated check blocks any Mode 2 label.
2. **Adversarial agent red-team:** a fresh agent session, given the frozen artifacts and a written checklist, that tries to break the claims. It checks for code drift, calibration-as-validation, prose-vs-table number mismatches, and solver or stochastic errors. Findings receive IDs and dispositions and are archived in the repository.
3. **Human domain-assumption checkpoints:** the scientist signs off on a named list of assumptions before freeze (units, parameter ranges, clinical plausibility of forcings and dosing granularity, equilibrium or regime type), and again before publication.

### 3.3 Mode 1 vs. Mode 2

The empirical "do not peek at the data" gate from `science-superpowers` does not fit mechanistic model construction. Building `cholesterol`, `hpt-axis`, and `t2d-ir` required numerical exploration, unit reconciliation, and solver tuning before any confirmatory run. Forbidding that work either made it illegitimate or made it invisible. The invisible case is documented: `hpt-axis` `case01` (commits `7c2fb35`, `7562f75`, `a5d2923`) bypassed the methodology directory entirely.

Separating the modes makes the boundary explicit. Where freeze-first discipline was followed, it worked: `hpt-axis` inv1 to inv3 (`973205d`→`b2594e5`, `7d359c1`→`e270b5b`, `9cd5ab5`→`60d7df4`) and all nine `t2d-ir` versions kept the order freeze → stamp → results. Those projects also reported real falsifications: `hpt-axis` inv1 retained H0, inv2 failed criteria 2 and 5, and inv3 failed criterion 2.

### 3.4 Stage-1 primary verdict and remediation labels

Remediation on the same data is the most common way confirmatory evidence degrades:

- `t2d-ir`: nine preregistered versions (`v0.1.0` → `v0.4.2`) produced three passes (`v0.1.1`, `v0.3.1`, `v0.4.2`). Every remediation was evaluated on Group B, the same data that drove the failure diagnosis.
- `cholesterol`: Stage-1 (`923ba43`) scored 2/4. Commit `64c8d28` redefined `crit1` and extended the horizon to `6,500 d`. Stage-2 (`4797b36`) became the headline `4/4 PASS`.

The rule in §4.3 prevents this. Remediation on diagnosis-driving data is useful and must be recorded, but it cannot supply the headline verdict.

### 3.5 Prior Outcome & Deviation

Deviations between plan, preregistration, and code were recorded inconsistently:

- `hpt-axis` inv3: `P_mass_0 = 0.068` in the question and plan, `0.094` in the preregistration and report, while `run_investigation3.py` solved for `x0`.
- `hpt-axis` Suite K: 32 rows planned (`n_mc = 50`), 16 rows run (`n_mc = 30`).
- `t2d-ir` `v0.3.0`: plan and preregistration disagreed on `crit4` and `G_glp_th` (`90/8` vs. `92/10` vs. `95/10`).
- `cholesterol` `v0.4.1`: preregistration stated `P = 28`; code at `9e2bf9a` already had `P = 30`.

A mandatory section records these changes (§4.4).

### 3.6 Calibration is not validation

`hpt-axis` `manuscript/manuscript.qmd` (around L135 and L295) fitted three seasonal amplitudes (`0.03`, `0.08`, `0.01`) to an athyreotic seasonal cohort, then reported the same cohort comparison (`94.5–100%` time-in-range) as validation. That is an in-sample fit and must be labelled as one. This is the most consequential error in the project evidence for manuscript claims.

## 4. Verification & Acceptance Criteria

### 4.1 COU and labels

- **AC-01.1** Each study MUST contain a COU record with: the question, the decision or inference, the QoIs with units, the population or regime, the acceptable error per QoI, and the assigned Risk Tier. A study without a COU record MUST NOT carry any Mode 2 label.
- **AC-01.2** Each result file, figure, and table MUST carry exactly one label: `exploratory`, `exploratory-remediation`, `confirmatory-stage1`, or `confirmatory-fresh-data`. An unlabelled result MUST be treated as `exploratory`.
- **AC-01.3** A Mode 1 session that consumes data MUST append an entry to the exploration log naming the datasets viewed, the parameters tuned, and any solver or horizon changes made. Mode 1 outputs MUST NOT be cited as confirmatory evidence.

### 4.2 Mode 2 sequence

- **AC-01.4** A Mode 2 run MUST follow this order, with each step committed before the next begins:
  1. preregistration document: COU, criteria with explicit units, equilibrium or regime declaration (Standard 02), calibration/validation roles (Standard 03), seeds, and runner reference;
  2. freeze commit and manifest (Standard 04);
  3. confirmatory run through the parameterized runner;
  4. red-team review of the frozen artifacts;
  5. generated results and verdict tables;
  6. report.
- **AC-01.5** Verdicts MUST be generated programmatically from result files. A hand-typed verdict or prose number that disagrees with the generated table is a verification failure.

### 4.3 Stage-1 primary verdict

- **AC-01.6** For each COU, the Stage-1 verdict MUST be reported as the headline result, even when later runs pass. Later runs MUST appear in the same table as Stage-1.
- **AC-01.7** Any change to a criterion definition, threshold, horizon, parameter value, dataset, or code made after a Stage-1 verdict is a **deviation**. A run that includes at least one deviation MUST be labelled `exploratory-remediation`, whether or not it passes.
- **AC-01.8** A run MAY be labelled `confirmatory-fresh-data` only if its evaluation dataset has `role: validation` and `status: available` in the dataset ledger (Standard 03) at freeze time and has not been consumed by any prior run for that COU.

### 4.4 Prior Outcome & Deviation section

- **AC-01.9** Every Mode 2 preregistration, report, and manuscript section that follows a failed or remediated run MUST contain a **Prior Outcome & Deviation** section with:
  1. a table of all prior runs (run ID, freeze tag, code commit SHA, verdict, role);
  2. a table of every deviation (item changed: criterion, threshold, horizon, parameter, dataset, or code; old value; new value; triggering diagnosis; commit SHA; expected verdict impact);
  3. the list of datasets consumed to date for this COU.

Template:

```markdown
### Prior Outcome & Deviation

| Run | Freeze tag | Code SHA | Verdict | Role |
| :--- | :--- | :--- | :--- | :--- |
| Stage-1 | `vX.Y.Z` | `<git SHA>` | 2/4 PASS | Primary |
| Remediation A | `vX.Y.W` | `<git SHA>` | 4/4 PASS | exploratory-remediation |

| # | Item changed | Old | New | Trigger (diagnosis) | Commit | Verdict impact |
| :-- | :--- | :--- | :--- | :--- | :--- | :--- |
| D1 | crit1 definition | `<old>` | `<new>` | `<file:line or diagnosis ref>` | `<git SHA>` | `<impact>` |

Datasets consumed for this COU: `<dataset_id>`, ...
```

### 4.5 Calibration vs. validation split

- **AC-01.10** Every dataset used in a study MUST hold exactly one role (`calibration`, `validation`, or `reserved`) in the dataset ledger (Standard 03).
- **AC-01.11** A validation claim MUST be supported only by datasets with `role: validation` whose `consumed_by` list is empty for that COU. A dataset that appears in a calibration role and is also used as validation for the same QoI MUST fail the check.
- **AC-01.12** A calibration fit MUST be reported as an in-sample calibration fit, with the fit dataset named, in the same table or figure as any related validation result.

### 4.6 Human checkpoints and red-team

- **AC-01.13** Before any Risk Tier 2 or 3 freeze, the scientist MUST sign off on a named list of domain assumptions recorded in the preregistration: units, parameter ranges, forcing and dosing granularity, and equilibrium or regime type. The sign-off is a committed note.
- **AC-01.14** Each Risk Tier 2 or 3 freeze MUST have an archived red-team report, produced in a session that did not author the model code. Each finding MUST have an ID and a disposition of `fixed`, `accepted-with-reason`, or `deferred-exploratory`.

## 5. Non-Goals & Anti-Patterns

**Non-goals**

- Formal regulatory submission templates (eCTD-style dossiers) or committee sign-off gates.
- A mandatory second human reviewer. A second human MAY be added and is never gating.
- Replacing the scientist's judgment with an automated score. Automated checks are necessary but not sufficient.
- Forbidding Mode 1 exploration. Exploration is required for model construction; it only needs labelling.

**Anti-patterns**

- **Silent remediation:** editing a criterion, horizon, or threshold in a new version without a deviation entry (the `cholesterol` `64c8d28` pattern).
- **Verdict laundering:** reporting the best of several remediated runs as the headline (`t2d-ir`: three passes out of nine versions, all evaluated on Group B).
- **Calibration as validation:** fitting parameters to a cohort, then presenting agreement with the same cohort as validation (`hpt-axis` manuscript, L135 and L295).
- **Scope inflation:** replacing "no multistability observed across N starts" with "globally unique" or "globally monostable". Scope language is defined in Standard 02.
- **Self-certifying review:** the model author marking their own red-team review as passed.
- **Plan ↔ prereg ↔ code drift:** copying parameters or criteria between documents by hand (examples in §3.5).
- **Unlogged exploration:** Mode 1 work done outside the exploration log (`hpt-axis` `case01`).
- **Continuous dosing without granularity:** presenting continuous doses where clinical products come in discrete steps.
