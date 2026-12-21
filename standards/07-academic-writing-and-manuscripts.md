---
id: standard-07
title: Academic Writing, Manuscript Numbers & Citation Integrity
status: draft
version: 0.2.0
applies_to: [manuscripts, reports, appendices, figures-and-tables, citations, model-papers]
related_adrs: [ADR-0004, ADR-0005, ADR-0006]
---

# Standard 07: Academic Writing, Manuscript Numbers & Citation Integrity

## 1. Purpose & Scope

This standard governs how a manuscript, report, or appendix presents numbers, symbols, equations, parameters, calibration and validation results, and citations. It exists so that every number in the text comes from a script, every symbol is defined where it is used, and every claim of validation points to data that played no role in calibration.

**In scope:** Quarto manuscripts and reports (under `docs/manuscript/`, Standard 08 §4.1), their appendices, figures, tables, captions, and bibliographies.

**Out of scope (defined elsewhere):** the calibration and validation rules themselves (Standard 01 §4.5), the provenance and ledger schema (Standard 03), the atlas and registry structure (Standard 05), and interface contracts (Standard 06).

Normative keywords follow RFC 2119.

## 2. Desired Outcomes

- **O1.** Every number in prose, tables, captions, and figure labels is rendered from a script-generated file.
- **O2.** Every state and symbol is introduced at or before its first equation, and every parameter is explained immediately after it appears.
- **O3.** Counts in prose match the code. A state count in the text equals the count in `src/`.
- **O4.** Notation and units are calibrated to the audience, and dosing is presented in the steps that products come in.
- **O5.** Sections and appendices are numbered consistently and cross-references resolve.
- **O6.** A calibration fit is never described as validation.
- **O7.** Every citation resolves to a verified record and a retrieval record.

## 3. Rationale & Project Evidence

### 3.1 Hand-typed numbers drifted

- `cholesterol` `21b457e` corrected hand-typed Jensen γ values, an `HFC` state classification, and symbol names (`research/01` §2.E).
- `hpt-axis` inv3 had `P_mass_0 = 0.068` in the plan and `0.094` in the preregistration, while the code solved for `x0` (`research/01` §2.A).
- `cholesterol` `v0.4.1` preregistered `P = 28`, while code at `9e2bf9a` already used `P = 30` (`research/01` §2.A).
- `hpt-axis` stated 21 equations where `src/` integrated 23 states (`research/03` §1).

### 3.2 Units and notation

Review of the mined manuscripts found these errors, caught by the scientist and not by the agents (`research/01` §3):

- continuous levothyroxine dosing (`143.24 mcg/day`) in place of discrete tablet steps (`12.5` and `25 mcg`), with a two-rung jump in place of one-rung titration;
- `mcg/day` and `mg/day` mixed across tables;
- ambiguous timing notation `t_k+/-`, which was flagged for definition in the text.

AGENTS.md hard guardrail 10 applies to all dosing schedules and unit conversions. The scientist signs off before they are used.

### 3.3 Calibration presented as validation

`hpt-axis` `manuscript/manuscript.qmd` (around L135 and L295) fitted three seasonal amplitudes (`0.03`, `0.08`, and `0.01`) to an athyreotic seasonal cohort. It then reported the same cohort comparison (`94.5–100%` time-in-range) as validation. This is the most consequential manuscript error in the project evidence (Standard 01 §3.6).

### 3.4 Citations

- `Saini 1995` carried two conflicting PMIDs, `7649065` and `28769263` (`research/01` §2.C).
- `hpt-axis` calibration targets `Kim2013`, `Gullo2017`, and `Yoshihara2018` were missing from `references/markdown/` and `references/pdfs/` (`research/01` §2.C).
- `citation_checker` is a built-in tool for DOI and PMID checks (`research/02` §1, row 8).

### 3.5 Numbering and cross-references

`research/02` §1 (row 8) lists consistent section and appendix (A–F) cross-references as a guardrail that the `hpt-axis` manuscript lessons showed to be missing. Quarto labels that resolve at render time remove that failure mode.

## 4. Verification & Acceptance Criteria

### 4.1 Programmatic numbers

- **AC-07.1 Rendered numbers only.** Every number in prose, tables, captions, figure labels, and figure alt text MUST be rendered from a script-produced CSV or JSON file, through an inline code expression or a generated include. Hand-typed numeric literals are a verification failure, with these exceptions:
  - section, appendix, figure, table, and equation numbers, which come from Quarto labels;
  - bibliographic years and volume numbers, which come from the bibliography;
  - dimensionless structural constants that the text defines as such (for example `1/2` in a Wright-Fisher variance formula).
- **AC-07.2 Units in the source.** Every rendered value MUST carry explicit units in its source table or column header (AGENTS.md hard guardrail 7; Standard 03 AC-03.8).
- **AC-07.3 Literal scan.** The verifier MUST scan manuscript sources for numeric literals outside code chunks and inline expressions, and MUST report each one. Each unexplained literal fails the check. The allowlist of exceptions in AC-07.1 is the only permitted list.
- **AC-07.4 Same values in captions.** Captions and alt text MUST use the same rendered values as the body text.
- **AC-07.5 Table provenance.** Each generated table MUST state, in its table note, the path and SHA-256 of its source CSV or JSON (Standard 03 AC-03.12).

### 4.2 Symbols, states, and equations

- **AC-07.6 Introduce before the equation.** Every state and symbol that appears in an equation MUST be introduced in the same section, before the equation or in the sentence immediately around it.
- **AC-07.7 Explain immediately after.** Every parameter MUST be explained immediately after its first appearance in an equation, before the next equation. The explanation MUST state: its meaning; its units (for example `[1/d]`); its value or distribution, rendered per AC-07.1; and its provenance key (Standard 03 AC-03.17).
- **AC-07.8 One notation.** Symbols in prose MUST use the names in `model_doc.yaml` (the authoritative symbol registry, verified by `dss check-symbols`; Standard 05 AC-05.12 and AC-05.13). A symbol that is renamed in the code MUST be renamed in `model_doc.yaml` and the text in the same revision.
- **AC-07.9 State and parameter counts from the registry.** Any state, parameter, or equation count in the text MUST be rendered from `model_doc.yaml` or from `src/` declarations (Standard 05 AC-05.14). The `hpt-axis` 21-vs-23 discrepancy is the reference failure.

### 4.3 Audience-calibrated notation and dosing

- **AC-07.10 Timing notation.** Timing notation MUST be defined once in the text, with its sign convention. The Phase 1 review flagged the notation `t_k+/-`; the definition MUST say what the `+/-` offset means and what `t_k` is.
- **AC-07.11 Discrete dosing.** A dosing schedule MUST use the strengths that clinical products come in. Continuous doses MAY appear only as a labelled intermediate for analysis, never as a recommendation. A schedule that changes dose by more than one available rung per step MUST be justified in the text (AGENTS.md hard guardrail 10).
- **AC-07.12 No mixed units in a table.** A table MUST NOT mix `mcg` and `mg` (or any other unit pair that differs by a factor of 1000) in one column or one row. Conversions happen in code, are logged, and need scientist sign-off (AGENTS.md hard guardrail 10).

### 4.4 Section and appendix numbering

- **AC-07.13 Main sections.** Main sections MUST be numbered `1` to `N`, and subsections `N.M`, by the renderer.
- **AC-07.14 Appendices.** Appendices MUST be lettered `A` to `F`. A seventh appendix requires a manuscript-level restructure decided by the scientist.
- **AC-07.15 Figure and table labels.** Main-text figures and tables MUST be numbered `Figure 1` and `Table 1`. Appendix figures and tables MUST carry the appendix letter and a sequence number, for example `Figure A1` and `Table B2`.
- **AC-07.16 Resolving cross-references.** Every cross-reference MUST use a Quarto label. The verifier MUST fail on any unresolved reference, and on any typed figure, table, section, or appendix number in the text.

### 4.5 Calibration and validation framing

- **AC-07.17 Role labels.** Every quantitative comparison to data MUST be labelled as either a calibration fit (in-sample) or a validation (held-out, Standard 01 AC-01.11). The label MUST name the dataset ledger ID (Standard 03 AC-03.17).
- **AC-07.18 Calibration captions.** A table or figure that compares a fit to the same data used for the fit MUST say "calibration" in its caption (Standard 01 AC-01.12).
- **AC-07.19 Validation words map to the ledger.** The words "validated", "validation", and "out-of-sample" MUST appear only next to a dataset whose ledger record has `role: validation` and an empty `consumed_by` list for that claim (Standard 01 AC-01.11; Standard 03 AC-03.18). The verifier MUST check each such sentence against the ledger.
- **AC-07.20 Scope language.** Claims about uniqueness, global stability, or absence of multistability MUST use the form in Standard 02 AC-02.30.

### 4.6 Citations

- **AC-07.21 Resolving keys.** Every citation key MUST resolve in the bibliography and to a retrieval record in `references/` or to a verified DOI or PMID (Standard 03 AC-03.20).
- **AC-07.22 Identifier verification.** Each DOI and PMID MUST be verified with `citation_checker`, or an equivalent check. The check output MUST be archived with the manuscript, and it MUST show that the title and first author match (Standard 03 AC-03.6). Conflicting identifiers MUST be resolved before the citation is used (Standard 03 AC-03.7).
- **AC-07.23 Locators.** A citation of a data table or figure MUST give its locator, for example `Table S4`.
- **AC-07.24 Unverified sources flagged.** A citation that has not been retrieved MUST be flagged in the manuscript source with a comment, and it MUST NOT support a quantitative claim.

### 4.7 Review and archiving

- **AC-07.25 Gates before submission.** A manuscript revision in `docs/manuscript/` MUST pass the literal scan (AC-07.3), the symbol and count checks (AC-07.8 and AC-07.9 via `dss check-symbols`), the validation-word check (AC-07.19), and the citation checks (AC-07.22). A revision that fails any gate MUST NOT be sent.
- **AC-07.26 Archived review.** A manuscript that presents Tier 2 or Tier 3 claims (Standard 05 §4.1) MUST have an archived red-team review, produced in a session that did not write the text (Standard 01 AC-01.14). The review checks prose numbers against the tables, claim labels, and citation status.

## 5. Non-Goals & Anti-Patterns

**Non-goals**

- Prescribing a journal's house style, word limits, or reference format.
- Automating the scientific argument, or judging its quality. The checks in this standard are necessary but not sufficient, and the scientist's domain judgment stays final (Standard 01 §5).
- Generating whole sections of a manuscript from templates.

**Anti-patterns**

- A state count typed by hand, for example `21` in the text when `src/` integrates 23 states (`hpt-axis`).
- Preregistered and reported values that differ from the code (`P_mass_0`, `P = 28` against `P = 30`).
- A calibration fit reported as "validated" against the same cohort (`hpt-axis` manuscript L135 and L295).
- Continuous levothyroxine dosing (`143.24 mcg/day`) in place of tablet steps (`12.5` and `25 mcg`).
- `mcg/day` and `mg/day` in one table.
- Appendix or figure numbers typed by hand (`Table 3` in the text when the label is `tbl-cal`).
- An appendix lettered `G`, or appendix figures without the appendix letter (`Figure 1` in Appendix B).
- Two PMIDs for one citation (`Saini 1995`), or a citation to a DOI that resolves to a different paper.
- A citation with no retrieval record that supports a quantitative claim.
- A red-team review written by the author of the text, or not archived.
