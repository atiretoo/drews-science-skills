---
id: standard-03
title: Parameter Provenance, Errata Audit & Calibration/Validation Ledger
status: draft
version: 0.2.0
applies_to: [model-parameters, calibration-datasets, validation-datasets, citations, reference-data-files]
related_adrs: [ADR-0005]
---

# Standard 03: Parameter Provenance, Errata Audit & Calibration/Validation Ledger

## 1. Purpose & Scope

Every parameter, prior, calibration target, and validation target used by a model MUST have a machine-readable provenance record. This standard defines:

- the pre-implementation errata audit;
- the YAML provenance schema and its status values;
- units on every quantity;
- SHA-256 checksums for referenced data files;
- the calibration/validation dataset ledger;
- citation integrity.

**In scope:** parameters in source code and scenario files, the reference data they use, and the citations that support them.

**Out of scope:** freeze mechanics and private-data handling (Standard 04), verification checks (Standard 02), and the study-level calibration/validation rules (Standard 01).

Normative keywords follow RFC 2119.

## 2. Desired Outcomes

- **O1.** A reader can trace any parameter value to its source, its table or equation, its errata status, and its units.
- **O2.** Discrepancies between a paper's table, its equations, and its published code are found before implementation, not after.
- **O3.** Calibration data and validation data are never confused. The ledger shows each dataset's role and whether it has been consumed.
- **O4.** Checksums verify identically on every supported platform.

## 3. Rationale & Project Evidence

### 3.1 Errata audits before coding

The `hpt-axis` prior-work survey (`references/markdown/`) caught four published errata before implementation: Wolff Table S4 units, a Hoermann table value that disagreed with the R script `gdp`, and a circadian term in p-THYROSIM. The synthesis identifies this as a step worth making formal.

### 3.2 Units and scale errors

- `hpt-axis` `case01` (`26b02cb`) built TSH 95% confidence intervals on the log scale instead of on the linear scale and then transformed them to log.
- `t2d-ir` `v0.4.x` used a threshold (`max_Re_lambda < -1e-4`) with no units, which left `d⁻¹` and `min⁻¹` ambiguous.

### 3.3 Checksums

- `t2d-ir` `v0.2.0` through `v0.4.0` mixed SHA-256 headers with 40-character git blob hashes. Several frozen checksum entries did not match the blobs at their freeze commits. Git identifiers and data digests must be kept apart.
- `Saini 1995` had two conflicting PMIDs (`7649065` and `28769263`).
- `hpt-axis` calibration targets `Kim2013`, `Gullo2017`, and `Yoshihara2018` were missing from `references/markdown/` and `references/pdfs/`. The manuscript cited them without retrievable sources.

### 3.4 Calibration versus validation

`hpt-axis` `manuscript/manuscript.qmd` (around L135 and L295) reported in-sample seasonal fits as validation (Standard 01 §3.6). In `t2d-ir`, Group B drove the failure diagnosis and was then reused for every remediation pass (Standard 01 §3.4). A ledger with a `consumed` status makes both situations visible and checkable.

### 3.5 One source of truth for symbols and parameters

The `cholesterol` symbol registry (`src/config/model_symbols.csv`) is a 55-byte, header-only file, although the rule requiring it originated in commit `40a4f49`. `hpt-axis` (102 rows) and `t2d-ir` (144 rows) implemented it. Hand-copied parameter tables drifted (Standard 01 §3.5). Each parameter in `scenarios/provenance/parameters.yaml` must therefore map to a registry key in `model_doc.yaml` (Standard 05 §4.3), and the verifier (`dss check-symbols`) must check coverage in both directions.

## 4. Verification & Acceptance Criteria

### 4.1 Pre-implementation errata audit

- **AC-03.1** Before the first implementation commit of a model, an errata audit MUST exist. For each parameter taken from a published source, it MUST compare (a) the table value, (b) the equation(s) that use the parameter, and (c) the published code, where code exists. It MUST record agreement or each discrepancy. The audit MUST live in `scenarios/provenance/errata-audit.md` (Standard 08 §4.1), not in `references/`.
- **AC-03.2** Each discrepancy MUST appear in the parameter's `errata_notes` field, with the adopted value, the reason, and the commit that records the resolution.
- **AC-03.3** Agent-authored critiques, red-team reports, or model reviews MUST NOT be stored in `references/`. That directory holds external literature and retrieval records only. Such reviews belong in a reviews or red-team directory.

### 4.2 YAML provenance schema

Each model has one provenance file at `scenarios/provenance/parameters.yaml` (Standard 08 AC-08.6). Every entry has these fields:

| Field | Type | Required | Notes |
| :--- | :--- | :---: | :--- |
| `symbol` | string | yes | Must match a key in `model_doc.yaml` (Standard 05 §4.3) |
| `value` | number | yes | Expressed in `units` |
| `units` | string | yes | e.g., `d^-1`, `mg`, `mg/dL`; never blank |
| `distribution` | object | yes | `family` (`fixed`, `lognormal`, `normal`, `uniform`, …) and either `cv` (dimensionless) or bounds in `units` |
| `source.doi` / `source.pmid` | string | yes, unless `status: calibrated` or `assumed` | Must resolve (AC-03.6) |
| `source.ref_key` | string | yes, if from literature | Citation key that resolves in `references/` |
| `source.table_figure` | string | yes, if from a paper | e.g., `Table S4` |
| `status` | enum | yes | `verified` \| `unverified_local` \| `calibrated` \| `assumed` |
| `errata_notes` | string | yes | Use `none found` when the audit is clean |
| `calibration_dataset_ids` | list | yes, if `calibrated` | Each ID must have role `calibration` in the ledger |
| `audit_commit` | git SHA | yes, if `verified` | Commit where the errata audit was recorded |

**Status definitions**

- **`verified`**: the value was checked against the source table or equation and against published code if it exists. Errata are resolved. The DOI or PMID resolves to the cited record.
- **`unverified_local`**: the value comes from an existing local note or model file and has not been checked against the primary source. Allowed in Mode 1 only, unless the parameter is in a sensitivity analysis (AC-03.10).
- **`calibrated`**: the value or distribution was set by fitting to a dataset in the calibration role. The fit datasets are listed. The same dataset cannot also verify the value.
- **`assumed`**: the value was chosen without a primary source, for example from physiological plausibility. The rationale must be in `errata_notes`, and the parameter must be in a sensitivity analysis (AC-03.10).

Illustrative entry (placeholder values; not a real parameter):

```yaml
parameters:
  - symbol: k_clear
    value: 0.035                 # illustrative
    units: "d^-1"
    distribution:
      family: lognormal
      cv: 0.25
    source:
      doi: "10.0000/placeholder"
      pmid: null
      ref_key: "AuthorYear"
      table_figure: "Table S4"
    status: verified
    errata_notes: "Table units disagree with Eq. 3; code uses the per-day value. Resolved to d^-1 in the audit."
    audit_commit: "0123456789abcdef0123456789abcdef01234567"
```

- **AC-03.4** Every parameter used by the model MUST have a provenance entry containing the fields above. The verifier MUST fail on a missing field, an unknown `status`, or a blank `units`.
- **AC-03.5** Every `calibrated` entry MUST list calibration dataset IDs, and each ID MUST resolve in the ledger (§4.5) with role `calibration`.
- **AC-03.6** For `status: verified`, the DOI or PMID MUST resolve to the cited record, and the title and first author MUST match the citation. If both identifiers are present, they MUST refer to the same record. Use `citation_checker` or equivalent.
- **AC-03.7** When two identifiers conflict for one citation, the conflict MUST be resolved before the entry reaches `verified`. The resolution goes in `errata_notes`.
- **AC-03.8** Every parameter, every output column in result files, and every threshold in a criterion MUST carry explicit units. Units appear either in the schema (`units` field), in a column header or sidecar `units` map, or in the criterion string. A unitless threshold MUST be justified as dimensionless in the text.
- **AC-03.9** Unit consistency MUST be checked automatically. Use a unit-aware library (e.g., `pint`) in scenario loading, or the units checklist in the `uncertainty-and-units` skill.
- **AC-03.10** Any parameter with `status: unverified_local` or `status: assumed` MUST be included in a Standard 02 sensitivity analysis before a Mode 2 freeze. Its result MUST be reported with the freeze.
- **AC-03.11** Intervals and summaries MUST be computed on the scale the reader will see, or transformed back to it. An interval built on a log scale and reported as a linear interval is a defect (`hpt-axis` `26b02cb`).

### 4.3 Checksums

- **AC-03.12** Every referenced tabular input (CSV, TSV, or equivalent) MUST be listed in a checksum manifest with SHA-256 digests. Format: `<64-hex digest>  <repo-relative path>`, one per line, LF line endings.
- **AC-03.13** SHA-256 is the only data checksum. Git object IDs (SHA-1 or SHA-256 repository hashes) MUST NOT appear in any field named `sha256` or in a data checksum manifest. Git SHAs are used only for commit pinning (Standard 04).
- **AC-03.14** Checksums MUST be computed over the exact bytes of the stored file, and MUST match on every supported platform. Set `.gitattributes` for tabular inputs (for example, `*.csv text eol=lf`, or `-text` if the files should be treated as binary) so a Windows checkout does not change line endings and therefore the digest.
- **AC-03.15** A checksum mismatch MUST fail the verifier. A frozen checksum MUST NOT be edited to match a changed file. A changed file is a new version (Standard 04).

### 4.4 Parameter units in the data ledger

- **AC-03.16** Every dataset column in the ledger MUST have units recorded (for example, `time: d`, `TSH: mIU/L`).

### 4.5 Calibration and validation dataset ledger

- **AC-03.17** A dataset ledger at `scenarios/provenance/datasets.yaml` MUST list every dataset used by any model, with these fields:

```yaml
datasets:
  - dataset_id: ds-cal-01            # illustrative
    path: data/derived/ds-cal-01.csv
    sha256: "<64 hex>"
    role: calibration                # calibration | validation | reserved
    status: available                # available | consumed | retired
    consumed_by: []                  # run IDs or freeze tags that examined it for diagnosis
    columns:
      time: "d"
      response: "mIU/L"
```

- **AC-03.18** A dataset's `status` MUST be set to `consumed` in the same commit that records the failure diagnosis which examined the dataset. From that commit on, the dataset MUST NOT serve as `validation` for the same COU (Standard 01 AC-01.8 and AC-01.11).
- **AC-03.19** A dataset that a `calibrated` parameter uses MUST have role `calibration`. A dataset used both to calibrate a parameter and to validate a claim about the same QoI MUST fail the check.
- **AC-03.20** Each calibration target MUST resolve to a retrieval record: a file in `references/` (PDF or extracted markdown), or a verified DOI or PMID with the checksum of the extracted table. Missing targets fail the check (cf. the missing `Kim2013`, `Gullo2017`, and `Yoshihara2018` sources in §3.3).

### 4.6 Privacy in provenance

- **AC-03.21** Provenance and ledger files MUST NOT contain individual-level values, identifiers, or dated clinical events. Individual-level series are handled under Standard 04 §4.8. Tracked provenance uses aggregate summaries and SHA-256 digests only.

## 5. Non-Goals & Anti-Patterns

**Non-goals**

- A full ontology or knowledge graph. The YAML schema and the symbol registry are sufficient.
- Mandating PEtab or SBML for parameter exchange. Support them on demand.
- Automatic literature retrieval in CI. Retrieval is manual and is recorded with a retrieval note.
- Replacing expert judgment on priors. The `assumed` status exists so that judgment is visible.

**Anti-patterns**

- Leaving placeholder values in a parameter file and marking them `verified`.
- An agent setting `status: verified` without a table or equation check.
- Copying parameter values between plan, preregistration, and code by hand.
- Writing a SHA-1 git identifier into a `sha256` field or checksum manifest.
- Calibrating a parameter on a dataset and then describing agreement with that dataset as validation.
- Silently editing a checksum to match a changed file.
- Treating an `assumed` value as a fact in a manuscript or report.
- Citing a DOI that resolves to a different paper, or keeping two PMIDs for one citation.
- Storing an agent-written critique in `references/`.
- Shipping CSVs with CRLF line endings whose digests differ between Windows and POSIX checkouts.
