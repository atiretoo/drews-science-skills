---
name: academic-manuscript-authoring-and-qa
description: Author and quality-check a Quarto manuscript or report that presents mechanistic ODE or stochastic model results. Enforces programmatic numbers rendered from CSV or JSON, equation-with-variable and parameter definition checks, state-count parity with src declarations, audience-appropriate notation and discrete dosing, consistent sections 1 to N and appendices A to F with Quarto cross-references, honest calibration-versus-validation disclosure, and scope language. Implements Standard 07 and templates/manuscript-checklist.md, and delegates bibliography and citation-claim auditing to the built-in citation_checker tool. Use when drafting, revising, or pre-submission checking a manuscript.
metadata:
  version: "0.1.0"
---

# Academic Manuscript Authoring and QA

Implements Standard 07 (academic writing, manuscript numbers, citation integrity) and the pre-submission checklist in `templates/manuscript-checklist.md`. Item IDs below (A1 to H4) refer to that checklist.

Governing rules: Standard 07 AC-07.1 to AC-07.26; Standard 01 AC-01.5, AC-01.6, AC-01.9, AC-01.11, AC-01.12; Standard 02 AC-02.7, AC-02.30; Standard 03 AC-03.3, AC-03.6, AC-03.13; Standard 05 AC-05.22, AC-05.23.

## When to use

- Drafting or revising a Quarto manuscript, report, or appendix that quotes model results.
- Running the pre-submission gates before a revision is sent.

Do not use this skill to check the model itself. Use `mechanistic-red-team-review` for code drift, solver, and stochastic checks. A Tier 2 or 3 manuscript also needs an archived red-team review from a session that did not write the text (AC-07.26).

## Stop-and-ask conditions

Stop and ask the scientist before:

- adopting an unverified parameter value, a unit conversion, or a dosing schedule (AGENTS.md guardrail 10);
- extrapolating beyond fitted bounds;
- adding a seventh appendix (AC-07.14);
- describing any comparison as validation when the ledger role is unclear.

## Step 0: Preflight

Fill the header of the checklist for this revision:

- Manuscript title and source file.
- Version `X.Y.Z`.
- Frozen results tag and code commit SHA (40 hex).
- QA log path. Use a repo-relative path under `reports/` and record it in the header.

Declare the risk tier. Tier 2 and Tier 3 claims need the review step in Step 9.

## Step 1: Numbers and results (A1 to A5; AC-07.1 to AC-07.5)

- **Source of truth.** Every number in prose, tables, captions, figure labels, and alt text comes from a script-produced CSV or JSON at the frozen tag. Insert values with inline expressions (`` `r expr` `` for R, `` `{python} expr` `` for Python) or with a generated include. Do not type numeric literals.
- **Permitted literals.** Only these may appear typed: Quarto label numbers, bibliographic years and volume numbers, and dimensionless structural constants the text defines as such (for example `1/2` in a variance formula). Anything else fails.
- **Literal scan (AC-07.3).** Run the project's literal scanner on the sources. It must list every numeric literal outside code chunks and inline expressions, and each one must be on the permitted list. If no scanner exists yet, do the scan manually, list the hits, and mark A1 `not run` in the QA log.
- **Units.** Each column header and each rendered value carries its unit in brackets, for example `k_el [1/d]`. Dimensionless quantities are marked `[-]`.
- **Intervals.** Compute intervals on the scale the reader sees (A5).
- **Verdicts.** Generated from result files at the frozen tag. The verdict table lists Stage-1 first, with later runs in the same table and labelled (A2, A3; AC-01.6).
- **Table notes.** Each generated table states the path and SHA-256 of its source file (AC-07.5).
- **Captions and alt text.** Use the same rendered values as the body (AC-07.4).

## Step 2: Model definition and symbols (B1 to B5; AC-07.6 to AC-07.9)

For every equation:

- **Before the equation.** Introduce each state and symbol in the same section, before the equation or in the sentence immediately around it (AC-07.6).
- **Immediately after.** Explain each parameter before the next equation. The explanation must state: meaning; units, for example `[1/d]`; value or distribution, rendered per Step 1; and provenance key from the ledger (AC-07.7).
- **Names.** Use the names in `model_symbols.csv`. If a symbol is renamed in code, rename it in text in the same revision (AC-07.8).
- **Counts.** Every state, parameter, and equation count in prose is rendered from the registry or from `src/` declarations. Record both counts as evidence: the `len(states)` value in `model_doc.yaml` and the state vector length in `src/` at the frozen tag. Any disagreement fails B2 (AC-07.9; the `hpt-axis` 21-versus-23 discrepancy is the reference failure).
- **Equilibrium or regime.** Wherever results refer to an equilibrium, cycle, or stationary distribution, declare the object type (`fixed_point`, `periodic_orbit(T)` with units, or `none (transient only)`) (B4; AC-02.7).
- **Stochastic models.** State the update order, RNG stream convention, and absorbing states (B5).

## Step 3: Audience and notation (C1 to C4; AC-07.10 to AC-07.12)

- Write a notation table for the intended audience: clinical, ecological, or population-genetic.
- Each quantity has exactly one symbol across sections, figures, and appendices (C1).
- Use one unit convention. Do not put `mcg` and `mg` in one column or row, and do not mix `mcg/day` with `mg/day` (C2; AC-07.12). Conversions are made in code, logged, and signed off by the scientist.
- Define timing notation once, with its sign convention. For example, if the text uses `t_k ± offset`, define `t_k` and what the offset means (AC-07.10).
- Dosing uses the discrete strengths and steps that clinical products come in, and the granularity is stated (C3; AC-07.11). Continuous doses are labelled as idealized intermediates and never presented as recommendations.
- A schedule that changes dose by more than one available step per adjustment is justified in the text. Otherwise stop and ask the scientist.

## Step 4: Structure and cross-references (D1 to D3; AC-07.13 to AC-07.16)

- **Main sections** are numbered `1` to `N` by the renderer, and subsections `N.M` (AC-07.13).
- **Appendices** are lettered `A` through `F`, in order, with no gaps. Titles match the cross-references (D1; AC-07.14).
- **Figures and tables.** Main text uses `Figure 1` and `Table 1`. Appendix figures and tables carry the appendix letter and a sequence number, for example `Figure A1` and `Table B2` (AC-07.15).
- **Cross-references** use Quarto labels only (for example `@sec-`, `@fig-`, `@tbl-`, `@eq-`). Never type a section, table, figure, equation, or appendix number. Every reference must resolve (D2; AC-07.16).
- **Equations in appendices** are included from the same source as the main text, not retyped, so they cannot drift (D3).
- Render with `quarto render <file> --to html`. The HTML goes to a gitignored output path and is never committed (H1; AC-05.22). Search the local render for unresolved references before accepting D2.

## Step 5: Calibration versus validation (E1 to E6; AC-07.17 to AC-07.20)

- **Role labels.** Every quantitative comparison to data is labelled as a calibration fit (in-sample) or as validation (held out). The label names the ledger dataset ID (AC-07.17; AC-01.12).
- **Calibration captions.** A table or figure that compares a fit to the same data used for the fit says "calibration" in its caption (AC-07.18).
- **Validation words.** Search the sources for `validat`, `out-of-sample`, `held-out`, and `predictive`. For each hit, check the ledger: the dataset must have `role: validation` and an empty `consumed_by` list for that claim. If the check fails, reword to "calibration fit" or "in-sample" (AC-07.19; AC-01.11).
- **Consumed datasets.** List every dataset consumed for the COU. None may appear in a validation role for that COU (E3).
- **Remediation.** If any remediation run exists, the Prior Outcome & Deviation section must have its three parts: the prior-runs table, the deviation table, and the consumed-dataset list (E4; AC-01.9). Stage-1 is the headline.
- **Scope language.** Use the form "no multistability observed across N = … starts and continuation over [a, b] (units)". "Globally unique" and "globally monostable" appear only with a proof (E5; AC-02.30; AC-07.20).
- **Domain of validity.** The Discussion states the valid domain and limitations. Any extrapolation is labelled as extrapolation (E6).

## Step 6: Parameters and citations (F1 to F5; AC-07.21 to AC-07.24)

- Label each parameter with status `unverified_local` or `assumed` in the text, and confirm it appears in a sensitivity analysis (F1).
- Every citation key resolves in the bibliography and to a retrieval record in `references/` or to a verified DOI or PMID (F2; AC-07.21).
- Data-table citations give a locator, for example `Table S4` (AC-07.23).
- A source that was not retrieved is flagged with a comment in the source file and cannot support a quantitative claim (AC-07.24).
- Store checksums as SHA-256 digests, not git object IDs (F5; AC-03.13).
- `references/` holds external literature and retrieval records only. It contains no agent-written critique (F4; AC-03.3).

### Delegate bibliography and citation-claim auditing to `citation_checker`

Use the built-in `citation_checker` tool for:

- DOI and PMID resolution, including whether title and first author match the citation (AC-03.6; AC-07.22);
- conflicting identifiers on one key, which must be resolved before use (for example, two PMIDs for one key);
- the bibliography audit, and whether each cited source supports the sentence it is attached to, where the tool supports that.

Pass it the citation keys and their DOIs or PMIDs from the bibliography file. Archive its output with the manuscript (F3). Where the tool verifies identifiers only, mark the sentence-level claim-support check as a manual reading item in the QA log. Do not re-implement DOI lookup in prose. If `citation_checker` cannot run in the session, mark F3 `not run`. Never mark it `pass`.

## Step 7: Hygiene and privacy (H1 to H4; AC-05.23; Standard 04 AC-04.25)

- Tracked files contain no personal names, no absolute home-directory paths (Windows user-profile or POSIX home prefixes), and no dated individual records (H2). Scan the sources and the bibliography for these patterns before each revision is sent.
- No individual-level data appears in any figure, table, or supplement (H3).
- `*.html`, `/_output/`, and `_freeze/` are gitignored. Rendered outputs are never committed (H4; AC-05.23).

## Step 8: Freeze and reproducibility (G1 to G5)

- Cite the freeze tag, the code commit SHA, and the scenario file SHA-256 in the manuscript (G1).
- Run the freeze manifest verifier at the cited tag and record its output, or mark G2 `not run` (G2).
- Run `git diff <freeze SHA>..HEAD -- <frozen paths>` and record that it is empty, or list the changed paths (G3).
- Confirm the archived red-team report exists and that each finding has an ID and a disposition (G4).
- Record the scientist's domain-assumption sign-off before the freeze and again before submission for Tier 3 (G5; AC-01.13).

## Step 9: Red-team handoff and submission gates

A Tier 2 or Tier 3 manuscript needs an archived red-team review from a session that did not write the text. Use the `mechanistic-red-team-review` skill, and have the reviewer check prose numbers against tables, claim labels, and citation status (AC-07.26).

Before a revision is sent, all four gates must pass: literal scan (AC-07.3), symbol and count checks (AC-07.8, AC-07.9), validation-word check (AC-07.19), and citation checks (AC-07.22) (AC-07.25). A revision that fails any gate is not sent.

## Step 10: QA log and sign-off

Write the QA log at the path recorded in Step 0. It lists every checklist item from A1 to H4 and G1 to G5, with its status and its evidence:

```markdown
# QA log: <manuscript> <version>

- Frozen results tag: <tag>
- Code commit: <40-hex>
- Risk tier: <1 | 2 | 3>

| Item | Status | Evidence |
| :--- | :--- | :--- |
| A1 | pass / fail / not run | <command and output, or reason> |
| ... | ... | ... |
| F3 | not run | citation_checker unavailable in session |
```

Every item is `pass`, `fail`, or `not run`. A check that was not run is never reported as `pass` (Guardrail 13). Before submission, list every `not run` item in the submission notes. The scientist's sign-off on domain assumptions is recorded separately (G5).
