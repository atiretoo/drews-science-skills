# Manuscript Pre-Submission Checklist

Implements Standard 07 (planned, Phase 3B). Until Standard 07 exists, this checklist is the operative rule set. It cites the Standard 01 to 04 criteria that already exist.

Mark each item `pass`, `fail`, or `not run`. A check that was not run is reported as `not run`, never as `pass` (Guardrail 13).

- Manuscript: `<title or file>`
- Version: `<X.Y.Z>`
- Frozen results tag: `<tag>`
- Code commit: `<git SHA, 40 hex>`
- QA log: `<path to QA log>`

## A. Numbers and Results

- [ ] **A1** Every number in text, tables, and figures comes from a script or from a CSV that a script produced. Evidence: `<prose-number check command and output>` or `not run`.
- [ ] **A2** Every table and figure is regenerated from the frozen results tag. No verdict is typed by hand (Standard 01 AC-01.5).
- [ ] **A3** The verdict table reports Stage-1 as the headline. Later runs appear in the same table with their labels (Standard 01 AC-01.6).
- [ ] **A4** Every quantity has units in its heading or column. Dimensionless quantities are marked `[-]`.
- [ ] **A5** Intervals are computed on the scale the reader sees (Standard 03 AC-03.11).

## B. Model Definition and Symbols

- [ ] **B1** Every state, input, and parameter is defined at first use, with units, and maps to a symbol-registry key.
- [ ] **B2** The state count in the manuscript equals `len(states)` in `model_doc.yaml` and the state vector length in `src/` at the frozen tag. Evidence: `<counts from each source>`.
- [ ] **B3** Equation count and symbol count agree with the atlas and the registry, in both directions.
- [ ] **B4** The equilibrium or regime type is declared wherever results refer to an equilibrium, a cycle, or a stationary distribution (Standard 02 AC-02.7).
- [ ] **B5** For any discrete-time or stochastic model, the update order, RNG streams, and absorbing states are stated.

## C. Audience and Notation

- [ ] **C1** Notation is consistent across sections, figures, and appendices. Each quantity has one symbol.
- [ ] **C2** Units follow one convention throughout. For example, `mg/day` and `mcg/day` are not mixed.
- [ ] **C3** Dosing and schedule statements use the discrete clinical product steps, with the granularity stated. Continuous doses are labelled as idealized.
- [ ] **C4** A notation table is provided for the intended audience (clinical, ecological, or population-genetic).

## D. Structure and Cross-References

- [ ] **D1** Appendices are labelled `A` through `F`, in order, with no gaps. Titles match the cross-references.
- [ ] **D2** Every cross-reference (section, table, figure, equation, appendix) resolves in the rendered HTML.
- [ ] **D3** Equations in the appendices match the equations in the main text.

## E. Calibration vs. Validation Honesty

- [ ] **E1** Each fitted parameter is labelled as an in-sample calibration fit, with its dataset named (Standard 01 AC-01.12).
- [ ] **E2** No dataset used for calibration or failure diagnosis is presented as validation for the same QoI (Standard 01 AC-01.11).
- [ ] **E3** Consumed datasets from the ledger are listed. None of them appears in a validation role for this COU.
- [ ] **E4** If any remediation run exists, the Prior Outcome & Deviation section is present, with its three required parts (Standard 01 AC-01.9).
- [ ] **E5** Scope language follows Standard 02 AC-02.30. "Globally unique" or "globally monostable" appears only with a proof.
- [ ] **E6** The valid domain and limitations appear in the Discussion. Any extrapolation is labelled as such.

## F. Parameters and Citations

- [ ] **F1** Each parameter with status `unverified_local` or `assumed` is labelled in the text and appears in a sensitivity analysis (Standard 03 AC-03.10).
- [ ] **F2** Each calibration target has a retrieval record in `references/`, or a verified DOI or PMID with the checksum of the extracted table (Standard 03 AC-03.20).
- [ ] **F3** DOIs and PMIDs resolve to the cited record, and the title and first author match. Evidence: `<citation_checker output>` or `not run`.
- [ ] **F4** `references/` contains no agent-authored critique or review (Standard 03 AC-03.3).
- [ ] **F5** Data checksums in the manuscript are SHA-256 digests, not git object IDs (Standard 03 AC-03.13).

## G. Freeze and Reproducibility

- [ ] **G1** The manuscript cites the freeze tag, the code commit SHA, and the scenario file SHA-256.
- [ ] **G2** The freeze manifest verifies at the cited tag with no mismatch. Evidence: `<verifier output>` or `not run`.
- [ ] **G3** No commit after the freeze changed a frozen path (Standard 04 AC-04.4). Evidence: `git diff <freeze SHA>..HEAD -- <frozen paths>` is empty.
- [ ] **G4** The red-team report is archived, and each finding has an ID and a disposition (Standard 01 AC-01.14).
- [ ] **G5** The domain-assumption sign-off is recorded before the freeze and again before submission. Required for Risk Tier 3 (Standard 01 AC-01.13).

## H. Build, Privacy, and Hygiene

- [ ] **H1** `quarto render <file>.qmd --to html` completes. The rendered HTML is not committed.
- [ ] **H2** Tracked files contain no personal names, no local home-directory paths, and no dated individual records (Standard 04 AC-04.25).
- [ ] **H3** No individual-level data appears in any figure, table, or supplement.
- [ ] **H4** `_freeze/` and `_output/` are gitignored.

## Sign-Off

Before submission, the QA log lists every item with its status and its evidence. Any item that is still `not run` is listed as `not run` in the submission notes.
