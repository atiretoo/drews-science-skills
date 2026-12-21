---
name: parameter-provenance-and-errata-audit
description: "Implements Standard 03 for model parameters, calibration targets, and reference data. Use before the first implementation commit of a model to run the errata audit, write the YAML provenance file with units and status, hash referenced CSVs with SHA-256, check units, and keep the calibration versus validation dataset ledger."
metadata:
  version: "0.2.0"
---

# Parameter Provenance and Errata Audit

Runbook for `standards/03-parameter-provenance-and-calibration.md` and `standards/08-repository-structure-and-migration.md`. Standard 03 holds the normative text. This file gives the steps. AC numbers refer to Standard 03.

## When to use

- Before the first implementation commit of a model (AC-03.1).
- When a parameter, prior, calibration target, validation target, or reference CSV is added, changed, or reclassified.
- Before a Mode 2 freeze (AGENTS.md guardrail 1): every parameter needs a complete provenance entry.

## Step 0: Declare the mode

State Mode 1 or Mode 2 before starting (AGENTS.md guardrail 1).

- Mode 1: `unverified_local` values are allowed. Outputs are hypotheses.
- Mode 2: every entry must be `verified`, `calibrated`, or `assumed`. An `unverified_local` or `assumed` entry must appear in a Standard 02 sensitivity analysis before the freeze, and its result is reported with the freeze (AC-03.10).

## Step 1: Errata audit (AC-03.1 to AC-03.3)

Create `scenarios/provenance/errata-audit.md`. Do not put it in `references/`.

For each parameter taken from a published source, compare three things:

1. the table value,
2. the equation or equations that use the parameter,
3. the published code, if code exists.

Record agreement, or each discrepancy, in a table:

| Symbol | Source (`ref_key`, table or figure) | Table value and units | Equation check | Code check | Finding | Resolution (adopted value, reason, commit) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |

Rules:

- Copy each discrepancy into that parameter's `errata_notes`, with the adopted value, the reason, and the commit that records the resolution (AC-03.2).
- A clean audit sets `errata_notes: none found`.
- Write the audit before the first implementation commit. Record that commit as `audit_commit` on every `verified` entry.
- Agent-written critiques and red-team reports go in a reviews directory, never `references/` (AC-03.3).

Categories of discrepancy seen in earlier projects (Standard 03 §3.1): unit errors in supplementary tables, a table value that disagrees with the published script, and a term present in code but absent from the equations.

## Step 2: Write `scenarios/provenance/parameters.yaml`

Each entry has these fields (Standard 03 §4.2):

| Field | Required | Notes |
| :--- | :---: | :--- |
| `symbol` | yes | Must match a key in `model_doc.yaml`, checked by `dss check-symbols` (Standard 05 AC-05.12, AC-05.13) |
| `value` | yes | Expressed in `units` |
| `units` | yes | Never blank. `[-]` for dimensionless |
| `distribution` | yes | `family` (`fixed`, `lognormal`, `normal`, `uniform`, …) and either `cv` (dimensionless) or bounds in `units` |
| `source.doi` / `source.pmid` | yes, unless `status` is `calibrated` or `assumed` | Must resolve (AC-03.6) |
| `source.ref_key` | yes, if from literature | Must resolve in `references/` |
| `source.table_figure` | yes, if from a paper | For example `Table S4` |
| `status` | yes | `verified` \| `unverified_local` \| `calibrated` \| `assumed` |
| `errata_notes` | yes | `none found` when the audit is clean |
| `calibration_dataset_ids` | yes, if `calibrated` | Each ID must have role `calibration` in the ledger |
| `audit_commit` | yes, if `verified` | Commit that records the errata audit |

Template (placeholders in angle brackets; a placeholder must never reach `status: verified`):

```yaml
parameters:
  - symbol: <registry key>
    value: <number, in units>
    units: "<units, e.g. d^-1>"
    distribution:
      family: <fixed | lognormal | normal | uniform>
      cv: <dimensionless value, or bounds in units>
    source:
      doi: "<doi or null>"
      pmid: "<pmid or null>"
      ref_key: "<citation key that resolves in references/>"
      table_figure: "<for example Table S4>"
    status: <verified | unverified_local | calibrated | assumed>
    errata_notes: "<none found, or each discrepancy with its resolution>"
    audit_commit: "<40-hex commit SHA>"
    calibration_dataset_ids: []
```

Status meanings:

- `verified`: checked against the table or equation, and against published code if it exists. Errata are resolved. The DOI or PMID resolves to the cited record.
- `unverified_local`: taken from a local note or model file, not checked against the primary source. Mode 1 only, unless the parameter is in a sensitivity analysis.
- `calibrated`: set by fitting to a dataset whose role is `calibration`. List the datasets. The same dataset cannot also verify the value.
- `assumed`: chosen without a primary source, for example from physiological plausibility. Give the rationale in `errata_notes`. It must be in a sensitivity analysis. Do not present it as a fact in a manuscript or report.

## Step 3: Units (AC-03.8, AC-03.9, AC-03.11)

- Every parameter, every output column, and every threshold carries units. They appear in the schema `units` field, in a column header or sidecar `units` map, or in the criterion string.
- A unitless threshold must be justified as dimensionless in the text. Dimensionless quantities use `[-]`.
- Check units automatically during scenario loading, with a unit-aware library such as `pint`, or with the units checklist in the `uncertainty-and-units` skill. That skill lives in a user-level skill set, not in this repository.
- Compute intervals on the scale the reader sees, or transform them back before reporting (AC-03.11). A log-scale interval reported as linear is a defect. An earlier project made this mistake with a TSH interval.

## Step 4: Checksums (AC-03.12 to AC-03.15)

- Keep one manifest at `scenarios/provenance/checksums.sha256`. Each line is `<64 lowercase hex digits>  <repo-relative path>`, with LF line endings.
- Hash the exact bytes of the stored file:

```python
import hashlib
from pathlib import Path

print(hashlib.sha256(Path("data/derived/<file>.csv").read_bytes()).hexdigest())
```

- Set line endings for tabular inputs in `.gitattributes`, for example `*.csv text eol=lf`. A Windows checkout that converts line endings changes the digest, so the same file gets two different digests on two platforms.
- Git object IDs never go in a `sha256` field or a checksum manifest (AC-03.13). Git SHAs are for commit pinning (Standard 04) only.
- A mismatch fails the verifier. Never edit a frozen checksum to match a changed file. A changed file is a new version (AC-03.15).

## Step 5: Dataset ledger `scenarios/provenance/datasets.yaml` (AC-03.16 to AC-03.20)

```yaml
datasets:
  - dataset_id: <id>
    path: <repo-relative path>
    sha256: "<64 hex>"
    role: <calibration | validation | reserved>
    status: <available | consumed | retired>
    consumed_by: []        # run IDs or freeze tags that examined this dataset for diagnosis
    columns:
      <column>: "<units>"
```

- Every column has units (AC-03.16).
- Set `status: consumed` in the same commit that records the failure diagnosis that examined the dataset. From that commit on, the dataset cannot serve as validation for the same context of use (AC-03.18, Standard 01 AC-01.8 and AC-01.11).
- A dataset that calibrates a parameter has role `calibration`. Using it to validate a claim about the same quantity of interest fails the check (AC-03.19).
- Each calibration target resolves to a retrieval record: a file in `references/` (PDF or extracted markdown), or a verified DOI or PMID with the checksum of the extracted table (AC-03.20). A missing target fails.

## Step 6: Citation integrity (AC-03.6, AC-03.7)

- A DOI or PMID must resolve to the cited record. The title and first author must match. If both identifiers are present, they must refer to the same record. Use `citation_checker` or an equivalent tool.
- Resolve conflicting identifiers before an entry reaches `verified`. Record the resolution in `errata_notes`.
- Do not mark `verified` without the table or equation check. Record retrieval manually, with a retrieval note.

## Step 7: Privacy (AC-03.21)

Provenance and ledger files hold aggregate summaries and SHA-256 digests only. No individual-level values, identifiers, or dated clinical events.

## Verifier checklist

The verifier must fail on each condition below. This skill describes the checks. It does not add a verifier script.

| Condition | AC |
| :--- | :--- |
| Missing field, unknown `status`, or blank `units` | AC-03.4 |
| `calibrated` entry with a missing dataset ID, or a dataset whose role is not `calibration` | AC-03.5, AC-03.19 |
| `verified` entry whose identifier does not resolve or does not match the citation | AC-03.6 |
| Unresolved identifier conflict | AC-03.7 |
| Column or threshold without units | AC-03.8, AC-03.16 |
| Checksum mismatch, or a git SHA in a `sha256` field | AC-03.13, AC-03.15 |
| `unverified_local` or `assumed` parameter missing from sensitivity analysis before a Mode 2 freeze | AC-03.10 |
| Consumed dataset used as validation | AC-03.18 |
| Calibration target without a retrieval record | AC-03.20 |
| Individual-level content in a provenance file | AC-03.21 |

## Anti-patterns

- Placeholder values in a parameter file marked `verified`.
- Setting `status: verified` without a table or equation check.
- Copying values between plan, preregistration, and code by hand.
- Writing a SHA-1 git identifier into a `sha256` field or checksum manifest.
- Calibrating on a dataset and then calling agreement with it validation.
- Editing a checksum to match a changed file.
- Treating an `assumed` value as established fact.
- Citing a DOI that resolves to a different paper, or keeping two PMIDs for one citation.
- Storing an agent-written critique in `references/`.
- Committing CSVs with CRLF line endings whose digests differ across platforms.

## Related files

- `standards/03-parameter-provenance-and-calibration.md`: normative text.
- `standards/01-modeling-lifecycle.md`: study-level calibration and validation rules.
- `standards/02-verification-sensitivity-and-dynamical-analysis.md`: sensitivity analysis.
- `standards/04-reproducibility-and-versioning.md`: freezes, commit pinning, versioning.
- `skills/model-documentation-and-diagram-atlas/SKILL.md`: symbol registry coverage.
