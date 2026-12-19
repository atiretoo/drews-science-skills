# ADR-0005: YAML scenarios, SHA-256-hashed CSVs, and provenance

## Metadata

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** 1 Scientist + Agents

## Context and Problem Statement

Phase 1 kept scenario configuration and provenance in flat CSV files and in prose. This caused four kinds of failure.

- **Metadata was not machine-checkable.** `model_symbols.csv` is the only structured registry, and it is incomplete or absent in some repos (`cholesterol` header-only at 55 bytes, `hpt-axis` 102 rows, `t2d-ir` 144 rows). Symbol drift followed: `hpt-axis` had 21 states in one place and 23 in another.
- **Checksums were inconsistent.** `t2d-ir` `v0.2.0` to `v0.4.0` mixed SHA-256 headers with 40-character git blob hashes, and several frozen checksum entries did not match the blobs at their freeze commits.
- **Citations and targets were incomplete.** The `Saini 1995` citation carried conflicting PMIDs (`7649065` vs. `28769263`). `hpt-axis` calibration targets `Kim2013`, `Gullo2017`, and `Yoshihara2018` were missing from both `references/markdown/` and `references/pdfs/`.
- **Prose numbers were typed by hand.** `cholesterol` commit `21b457e` fixed hand-typed Jensen γ values, an `HFC` state classification, and symbol names that had drifted from the code. The manuscript's calibration and validation numbers drifted the same way.

Private clinical inputs also appeared in public repos, for example dated personal series under `hpt-axis` `data/raw/` and `references/markdown/`. Those inputs are quasi-identifiers.

PEtab separates model, experiment, and calibration data into a YAML file plus TSV tables. That is the closest accepted precedent for this problem.

## Decision Drivers

- Every scenario must be reproducible from one file plus the hashed inputs it cites.
- Large tabular data must be referenced, not inlined, and every reference must carry a SHA-256 hash.
- Provenance (source, units, errata, calibrated or fixed status, uncertainty) must be a field, not a footnote.
- Prose numbers must come from result tables at render time.
- Migration from the current `model_symbols.csv` must be incremental, not a big-bang rewrite.
- Private clinical data must not be committed to a public repo.

## Considered Options

- **A. Status quo:** flat CSVs and prose for provenance, with `model_symbols.csv` as an optional convention.
- **B. One YAML per modeling scenario plus SHA-256-hashed CSVs, with a provenance block, and `model_symbols.csv` kept as the symbol registry:** the chosen option.
- **C. Full serialization standard (SBML, SED-ML, PEtab) for every script:** as specified by the external standards.
- **D. One monolithic YAML holding all scenarios and all parameters:** a single file per repo.

## Decision Outcome

Chosen option: "B. One YAML per modeling scenario plus SHA-256-hashed CSVs, with a provenance block, and `model_symbols.csv` kept as the symbol registry", because it fixes the metadata, checksum, and citation failures without forcing a serialization standard onto every script. Option C is excessive for Python and R scripts, and the external standards say so too (SBML and SED-ML can be supported on import and export when needed). Option D makes every change touch one large file and is hard to review.

### Scenario YAML

Each modeling scenario has one YAML file under the project's scenario directory. It contains:

- `scenario`: identifier, description, mode (Mode 1 or Mode 2, per ADR-0004), and parent scenario if any.
- `code`: repo name, commit or tag SHA, and the entry point.
- `parameters`: each with `value`, `units`, `distribution` or uncertainty (for example CV), `calibrated: true | false`, and a `provenance` block.
- `provenance`: for each parameter or target, `source` (DOI or PMID), `citation_key`, `retrieval` (`retrieved` or `unverified`), `errata_vs_paper` (`none` or a description), and the date of verification.
- `seeds`: the RNG seed or seed stream for each replicate set, and the stream layout.
- `compute`: solver, tolerances (`rtol`, `atol`), horizon, and replicate count.
- `inputs`: each large CSV as a repo-relative path plus `sha256`.
- `outputs`: result tables and their hashes, for prose rendering.

For stochastic population and population-genetics models, `seeds` and `compute` include the replicate count and the stream layout. Replicate sizing is recorded here so it can be checked (see ADR-0004 verification).

### Large CSVs and Hashing

- Large tabular inputs and outputs are referenced by repo-relative path and SHA-256 hash. A YAML file never inlines them.
- Hashes use SHA-256 only. Git blob hashes are not used as checksums.
- `verify_freeze.py` (ADR-0004) recomputes every hash before a verdict.

### Symbol Registry Migration

`model_symbols.csv` stays as the symbol registry. It is not replaced with YAML, because it describes symbols rather than scenarios. Migration is incremental:

1. Add a coverage check that compares the symbols in `model_symbols.csv` with the state and parameter names in `src/`, and fails on any mismatch. This fixes the `hpt-axis` 21 vs. 23 drift.
2. Populate the `cholesterol` `model_symbols.csv`, which is currently header-only, from `src/`. This closes the gap that the release checklist assumed was filled.
3. New scenarios are written as YAML from the start and cite the registry by hash.
4. Existing scenarios are converted when next frozen, not all at once.

### Prose Numbers

Every number in prose, including the manuscript, is rendered from a result table at build time. Hand-typed numbers are a defect. This applies to calibration and validation values as well.

### Privacy

Private clinical or personal inputs are never committed to a public repo. Their scenario YAML records the hash and an access note only. The data itself lives in a gitignored directory or in encrypted storage, and the repo must not record its location in a way that identifies the person.

### Consequences

- Positive: Every scenario is reproducible from one file and the hashed inputs it cites.
- Positive: Provenance, units, and calibrated status are explicit fields that a checker can read.
- Positive: The schema is close to the PEtab YAML-plus-TSV split, which reduces the need for a bespoke convention.
- Positive: Prose numbers cannot silently drift from the tables.
- Negative: Schema maintenance and a validator to write and keep current.
- Negative: Hashing large CSVs adds time to verification. Hashes should be cached by path and modification time, and recomputed for freeze verification.
- Negative: Existing scenarios must be converted over time, so for a while the repos will mix formats. The migration steps above limit this.
- Negative: Storage of large CSVs (tracked versus external) is not decided here and must be settled in a follow-up.

## Evidence and Links

- `research/01-project-lessons-synthesis.md` §2.C (Citation and checksum integrity: `t2d-ir` `v0.2.0`–`v0.4.0`; `Saini 1995`; missing `hpt-axis` targets; the rule for citation keys, provenance tags, and SHA-256).
- `research/01-project-lessons-synthesis.md` §2.A (Single source of truth for plan, prereg, and manuscript).
- `research/01-project-lessons-synthesis.md` §2.E (`model_symbols.csv` schema; `cholesterol` `21b457e` prose numbers).
- `research/01-project-lessons-synthesis.md` §2.D (Data privacy).
- `research/02-external-standards-and-gap-analysis.md` §2 (COMBINE, PEtab, SBML, SED-ML, FAIR4RS; reject mandatory serialization).
- `cholesterol` commits `21b457e` and `40a4f49`; `hpt-axis` `src/config/model_symbols.csv`; `t2d-ir` `src/config/model_symbols.csv`.
- Related: ADR-0004 (freezes and verifier), ADR-0006 (documentation of the same metadata).
