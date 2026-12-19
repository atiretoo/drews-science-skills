---
id: standard-06
title: Cross-Model Interface Contracts, Coupling Provenance & Pinning
status: draft
version: 0.1.0
applies_to: [cross-model-coupling, producer-consumer-pairs, interface-exports, sibling-repository-dependencies, coupling-functions]
related_adrs: [ADR-0004, ADR-0005]
---

# Standard 06: Cross-Model Interface Contracts, Coupling Provenance & Pinning

## 1. Purpose & Scope

This standard governs what one model passes to another. It defines one contract per producer and consumer pair, the schema and units of every crossing value, the provenance and invariants of coupling functions, the export manifest, the pinning of the consumer to a producer commit, and the sensitivity checks for normalization choices that change coupling strength.

**In scope:** any value that a producer model exports and a consumer model reads: forcings, fold-multipliers, feedback terms, and coupling strengths.

**Out of scope (defined elsewhere):** freeze and lockfile mechanics (Standard 04), the symbol registry and atlases (Standard 05), parameter provenance (Standard 03), and verification of each model on its own (Standard 02).

Normative keywords follow RFC 2119.

**Definitions**

- **Producer:** the model that computes and exports a value.
- **Consumer:** the model that reads the export.
- **Contract:** the document `docs/interfaces/<producer>_to_<consumer>.md` in the consumer or shared repository.
- **Coupling function `f_k`:** a function that maps a producer quantity to a consumer multiplier, for example a bounded Hill-type fold-multiplier.
- **Fold-multiplier:** a dimensionless factor `f_k` applied to a consumer rate or parameter. Units `[-]`.
- **Reference invariant:** a property a coupling function must satisfy at its reference point, for example `f_k(1.0) = 1.0` [-] at the euthyroid or baseline reference.
- **Export manifest:** the JSON or YAML file written by the producer that describes an export (§4.4).
- **Normalization:** a scale choice in a coupling, for example a division by a baseline product or a power of a scale parameter.

## 2. Desired Outcomes

- **O1.** Each producer and consumer pair has exactly one contract, which states the schema and the units.
- **O2.** Every value crossing the boundary carries explicit units, and dimensionless multipliers are declared as `[-]`.
- **O3.** Coupling functions have documented provenance, bounds, and invariants, and the invariants are tested across every profile the contract declares.
- **O4.** A consumer runs against an exact producer commit, and cannot silently import a different one.
- **O5.** A normalization change that alters coupling strength is detected and reported as a sensitivity, not discovered later as an unexplained shift.

## 3. Rationale & Project Evidence

### 3.1 The reference contract

`hpt-axis` `docs/interfaces/hpt_to_cholesterol_v050.md` is the reference pattern. It contains the schema, units, bounded Hill provenance, the `f_k(1.0) = 1.0` euthyroid invariant, an R integration snippet, and a JSON export manifest under `results/inv2/exports/cholesterol_forcings/`. The synthesis records this as a major success (`research/01` §2.C).

### 3.2 Gaps in the reference contract and its consumer

- The contract referred to its consumer by a local path. A local path cannot be reproduced on another machine (Standard 04 AC-04.25).
- It listed a stale producer version (`v0.2.0-dev` against `0.3.2-dev`). The contract and the producer had diverged without a check.
- `t2d-ir` imported `../hpt-axis/src` through `sys.path`, without a pinned commit and without a declaration in `pyproject.toml` (`research/01` §2.C; Standard 04 §3.4).

### 3.3 Normalization changes coupling strength

`t2d-ir` moved from `v0.4.0` to `v0.4.1`. The change in feedback normalization (`GT/(p50·bT)` and `p50_scale^(1/p[52])`) reduced `max|L|` from `0.1065` to `0.000584`. That is a 180× shift in coupling strength with no model-structure change (`research/01` §2.C). A contract that does not record normalization hides this kind of change. Standard 06 §4.6 makes it a checked sensitivity.

## 4. Verification & Acceptance Criteria

### 4.1 Contract document

- **AC-06.1 One contract per pair.** Each producer and consumer pair MUST have exactly one contract document at `docs/interfaces/<producer>_to_<consumer>.md`. Two contracts for the same pair MUST NOT coexist.
- **AC-06.2 Required sections.** A contract MUST contain these sections:
  1. scope and the quantities exported;
  2. producer: repository, version, and the commit SHA of the export it documents;
  3. consumer: repository and the commit SHA the consumer is pinned to (§4.5);
  4. schema table (§4.2);
  5. coupling functions and their provenance (§4.3);
  6. invariants and their golden-file tests (§4.3);
  7. export manifest path and normalization (§4.4, §4.6);
  8. changelog.
- **AC-06.3 Semantic versioning.** A contract MUST be versioned under Standard 04 AC-04.8. While the major version is `0`, any change that alters the interface is a MINOR bump. A field removal, rename, unit change, or change in the meaning of a coupling function MUST be recorded in the changelog with the producer commit. A documentation-only change is a PATCH bump.
- **AC-06.4 Contract status.** A contract MUST carry `status: draft` or `status: active`. Only an `active` contract MAY be cited in a Mode 2 freeze (Standard 04 AC-04.1).

### 4.2 Schema and units

- **AC-06.5 Units on every field.** Every field in the schema MUST declare `units`. Dimensionless fold-multipliers MUST declare `[-]`. AGENTS.md hard guardrail 7 applies. A unitless field is a verification failure.
- **AC-06.6 Declared range.** Every field MUST declare its valid range in its units. The consumer MUST reject a value outside the range with an error and MUST NOT clip it silently (Standard 02 AC-02.3 for logged clamping).

Illustrative schema entry (placeholder values, not a real interface):

```yaml
interface:
  producer: {repository: example-producer, version: "0.0.0-example", commit: "<40 hex>"}   # illustrative
  consumer: {repository: example-consumer, commit: "<40 hex>"}                             # illustrative
  fields:
    - name: f_k_example
      meaning: "fold-multiplier on an illustrative consumer rate"
      units: "[-]"
      range: [0.0, 10.0]          # illustrative bounds, to be justified in the contract
      reference_value: 1.0        # the reference invariant point (AC-06.9)
```

### 4.3 Coupling-function provenance and invariants

- **AC-06.7 Provenance per coupling function.** Each coupling function MUST record: its symbol; its equation; its bounds and the justification for them; its source, using the Standard 03 provenance fields (DOI or PMID, or the calibration dataset ID); its status (`verified`, `calibrated`, or `assumed`, Standard 03 §4.2); and the commit that introduced it.
- **AC-06.8 Bounded forms.** Bounded forms such as Hill functions MUST use the overflow-safe split forms in Standard 02 AC-02.3. Polynomial fits MUST be evaluated only inside their fitted interval. Outside it, the function MUST either raise an error or clamp with a logged flag, and the flag count MUST be reported.
- **AC-06.9 Reference invariant across profiles.** Every coupling function MUST satisfy its reference invariant (for example `f_k(1.0) = 1.0` [-]) for every profile the contract declares, for example every sex and baseline combination. The invariant MUST be tested by golden-file tests:
  1. a golden file per profile holds the expected values at the reference input;
  2. the test asserts `|f_k(reference) − expected| ≤ tol`, with `tol` stated in `[-]` in the contract;
  3. the golden file's SHA-256 is recorded in the contract, and it is compared on every verification run.
- **AC-06.10 Golden files are not edited to pass.** A golden file MAY be regenerated only when the coupling function changes. The regeneration MUST be recorded in the changelog under AC-06.3. A failing golden test with no changelog entry MUST fail verification.

### 4.4 Export manifest

- **AC-06.11 Manifest content.** Every export (JSON or YAML) MUST carry: the producer repository; the producer git commit SHA (40 hex characters); the producer version; the export schema version; the command that generated the export; the field list with units; and the SHA-256 of each exported data file (Standard 03 AC-03.12).
- **AC-06.12 No wall-clock timestamps.** The manifest MUST NOT contain a wall-clock timestamp. The commit SHA identifies the export, and a timestamp would make the manifest non-reproducible.
- **AC-06.13 Generated by the producer.** The manifest MUST be written by the producer's script. Hand-written manifests are forbidden. The reference location is `results/<run>/exports/<name>/*.json` in the producer repository (the `hpt-axis` pattern).

### 4.5 Consumer pinning

- **AC-06.14 No relative or sibling imports.** A consumer MUST NOT import producer code through relative paths, `sys.path` manipulation (`../<repo>/src`), or local absolute paths. This extends Standard 04 AC-04.16.
- **AC-06.15 Git source pinned to a SHA.** The producer MUST be declared as a git source pinned to a commit SHA in `[tool.uv.sources]` (for example `rev` set to a 40-hex commit), or vendored at a recorded SHA. The pinned SHA MUST appear in the consumer's freeze manifest (Standard 04 AC-04.1, item 8).
- **AC-06.16 Loader checks the pin.** The consumer's loader MUST compare the export manifest's producer commit SHA with the pinned SHA. A mismatch MUST fail.
- **AC-06.17 No local paths in contracts.** A contract MUST name repositories and commit SHAs, not local paths. The verifier MUST fail on a home-directory prefix in any contract (Standard 04 AC-04.25).

### 4.6 Normalization sensitivity

- **AC-06.18 Declared normalization.** Each coupling whose strength depends on a normalization MUST declare the normalization formula in the contract. The formula MUST include every scale and power used.
- **AC-06.19 Coupling-strength summary.** Each such coupling MUST report a summary of its strength (for example `max|L|`) with units, for every normalization variant that has been used. The summary MUST be recomputed when the normalization changes.
- **AC-06.20 Change threshold.** A change in the strength summary greater than a declared threshold between versions MUST be recorded in the changelog. If a frozen result depends on that coupling, the change MUST be handled as a deviation under Standard 01 AC-01.7.
- **AC-06.21 Regression test for the reference case.** The `t2d-ir` `v0.4.0` to `v0.4.1` normalization change MUST be a regression test. Re-running the two recorded normalizations MUST reproduce the recorded `max|L|` values (0.1065 and 0.000584, both [-]) within the declared tolerance. A test that does not reproduce them fails.
- **AC-06.22 Parity canary for re-implementations.** If the consumer re-implements a coupling in another language, the parity canary in Standard 02 AC-02.13 MUST cover that coupling.

## 5. Non-Goals & Anti-Patterns

**Non-goals**

- A universal ontology of quantities. The schema table and the units are sufficient.
- A runtime service or API between models. Coupling is by exported files pinned to commits.
- Automatic compatibility negotiation between producer and consumer versions.
- Mandating SBML or COMBINE serialization of couplings (Standard 03 non-goals).

**Anti-patterns**

- `sys.path.insert("../<repo>/src")`, or any other relative or local import of a sibling repository (`t2d-ir` in `research/01` §2.C).
- A contract that names its consumer or producer by a local absolute path.
- A contract whose producer version lags the producer repository (`v0.2.0-dev` against `0.3.2-dev`).
- A coupling field without units, or a fold-multiplier without `[-]`.
- Clipping a coupling silently when its input leaves the fitted range.
- Editing a golden file to make a failing invariant pass.
- Hand-writing an export manifest, or adding a wall-clock timestamp to it.
- Changing a normalization in a patch release, with no changelog entry and no strength summary.
- Citing a coupling strength without its normalization (the `t2d-ir` `v0.4.0`–`v0.4.1` case).
