# Interface Contract: `<producer>` to `<consumer>`

Cross-model coupling contract (Standard 06, planned). Copy to `docs/interfaces/<producer>_to_<consumer>_v<X.Y.Z>.md`. Each contract version is immutable. A breaking change gets a new contract version.

## 1. Identity and Pinning

| Field | Producer | Consumer |
| :--- | :--- | :--- |
| Repository | `<producer-repo>` | `<consumer-repo>` |
| Version | `<X.Y.Z>` (from `[project] version`) | `<X.Y.Z>` |
| Pinned commit (40 hex) | `<git SHA>` | `<git SHA>` (the commit that imports the producer) |
| Declared in | producer tag `<vX.Y.Z>` | `pyproject.toml`, `[tool.uv.sources]`, `rev = "<git SHA>"` |
| Paths used | `<src/module.py>` | not applicable |

- Contract ID: `<producer>-to-<consumer>`
- Contract version: `<X.Y.Z>`
- Direction: `one-way` or `bidirectional`. For a bidirectional contract, list each direction as its own rows in §2.

Rules (Standard 04 AC-04.16): the consumer does not import producer code through relative paths or `sys.path`. The producer version and commit above must match the manifest in §6.

## 2. Coupling Variables: Schema and Units

| Name | Symbol | Direction | Type | Units | Domain | Producer field | Consumer field | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `<name>` | `<f_k>` | `<producer to consumer>` | `float64` | `[-]` | `[0, 1]` | `<path>` | `<path>` | `<notes>` |

Every exchanged variable has units. Dimensionless values are `[-]`. Times are `<d | min>`.

## 3. Bounded Transfer Function Provenance

List each function that maps one model's output to the other model's input (for example, a Hill term or a cubic polynomial fit).

| Function | Symbol | Form | Parameters (symbol, value, units, provenance) | Fitted bounds [units] | Fit dataset (ID, role) | Out-of-bounds policy | Flags reported |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `<name>` | `<f_k>` | `<form, e.g. Hill with overflow-safe split>` | `<k_1 = value [unit], provenance/parameters.yaml#k_1>` | `[<a>, <b>] <unit>` | `<ds_id>, calibration` | `error` or `clamp_with_flag` | `<count per run>` |

Rules:

- Evaluate a polynomial only inside its fitted bounds. Outside them, raise an error or clamp with a logged flag (Standard 02 AC-02.3).
- A fit dataset in the calibration role cannot serve as validation for this coupling (Standard 03 AC-03.19).
- A change to a form, a fitted bound, or a parameter value is a contract version change.

## 4. Reference Invariants

Each invariant is tested in the verification suite on every profile listed in §5.

| ID | Statement | Test | Tolerance |
| :--- | :--- | :--- | :--- |
| `INV-01` | `f_k(1) = 1` for every profile (reference-state normalization) | evaluate at reference input `1 [-]` | `atol = 1.0e-12 [-]` |
| `INV-02` | `0 ≤ f_k(x) ≤ 1` on the fitted domain | evaluate on a grid over `[<a>, <b>]` | `atol = 1.0e-12 [-]` |
| `INV-03` | `f_k` is continuous at the fitted bounds | difference across each bound | `atol = <value> [-]` |
| `INV-04` | Exchanged variables carry the units in §2 | units check (`pint` or the `uncertainty-and-units` checklist) | exact match |

## 5. Profiles and Golden-File Tests

| Profile ID | Description | Input file | SHA-256 |
| :--- | :--- | :--- | :--- |
| `<profile-id>` | `<description>` | `<path>` | `<64 hex>` |

Golden-file test specification:

| Test ID | Profile | Golden output | SHA-256 | Comparison | Tolerance | Pass criterion |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `GF-01` | `<profile-id>` | `<path>` | `<64 hex>` | per-column maximum absolute difference | `atol = <value> <unit>`, `rtol = <value> [-]` | every column within tolerance |

Golden-file rules:

- The producer generates golden outputs at the pinned commit, with a tracked script. Nobody hand-edits them.
- Golden files use LF line endings. The SHA-256 is over exact bytes (Standard 03 AC-03.14).
- A golden-file change requires a new contract version and a new freeze (Standard 04 AC-04.5).
- Golden tests run in the consumer's verification suite and in the freeze check. A failure blocks the freeze.

## 6. JSON Manifest

The producer writes one manifest per export run to `<export directory>/<contract_id>.json`. The consumer validates the manifest against the schema in §6.1 before use.

### 6.1 Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Cross-model interface manifest",
  "type": "object",
  "required": ["contract_id", "contract_version", "producer", "consumer", "generated_utc", "variables", "profiles", "invariants"],
  "additionalProperties": false,
  "properties": {
    "contract_id": {"type": "string", "minLength": 1},
    "contract_version": {"type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$"},
    "producer": {"$ref": "#/$defs/repo_pin"},
    "consumer": {"$ref": "#/$defs/repo_pin"},
    "generated_utc": {"type": "string", "format": "date-time"},
    "variables": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["name", "units", "domain"],
        "properties": {
          "name": {"type": "string"},
          "units": {"type": "string", "minLength": 1},
          "domain": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number"}}
        }
      }
    },
    "profiles": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "file", "sha256"],
        "properties": {
          "id": {"type": "string"},
          "file": {"type": "string"},
          "sha256": {"$ref": "#/$defs/sha256"},
          "rows": {"type": "integer", "minimum": 0}
        }
      }
    },
    "invariants": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "statement", "units", "atol"],
        "properties": {
          "id": {"type": "string"},
          "statement": {"type": "string"},
          "units": {"type": "string"},
          "atol": {"type": "number", "minimum": 0}
        }
      }
    }
  },
  "$defs": {
    "git_sha": {"type": "string", "pattern": "^[0-9a-f]{40}$"},
    "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
    "repo_pin": {
      "type": "object",
      "required": ["repository", "version", "commit"],
      "properties": {
        "repository": {"type": "string"},
        "version": {"type": "string"},
        "commit": {"$ref": "#/$defs/git_sha"}
      }
    }
  }
}
```

### 6.2 Example instance

All-zero digests and commits are placeholders. Replace them with real values from the export run.

```json
{
  "contract_id": "producer-to-consumer",
  "contract_version": "0.1.0",
  "producer": {"repository": "producer-repo", "version": "0.1.0", "commit": "0000000000000000000000000000000000000000"},
  "consumer": {"repository": "consumer-repo", "version": "0.1.0", "commit": "0000000000000000000000000000000000000000"},
  "generated_utc": "2000-01-01T00:00:00Z",
  "variables": [
    {"name": "f_k", "units": "[-]", "domain": [0.0, 1.0]}
  ],
  "profiles": [
    {"id": "profile-a", "file": "exports/profile-a.csv", "sha256": "0000000000000000000000000000000000000000000000000000000000000000", "rows": 0}
  ],
  "invariants": [
    {"id": "INV-01", "statement": "f_k(1) = 1 for every profile", "units": "[-]", "atol": 1.0e-12}
  ]
}
```

## 7. Consumer Integration

Python (run from the consumer repository root, which the consumer finds through `pyproject.toml`):

```python
import hashlib
import json
from pathlib import Path

manifest = json.loads(Path("<export directory>/<contract_id>.json").read_text(encoding="utf-8"))
assert manifest["contract_version"] == "<X.Y.Z>", "contract version mismatch"
for profile in manifest["profiles"]:
    digest = hashlib.sha256(Path(profile["file"]).read_bytes()).hexdigest()
    assert digest == profile["sha256"], f"checksum mismatch: {profile['file']}"
```

R consumers can use `jsonlite::fromJSON()` for the manifest and `digest::digest(file = path, algo = "sha256")` for the checksums.

## 8. Change Control

- A breaking change (schema, units, bounds, form, invariant tolerance, or golden output) gets a new `contract_version`. While the major version is `0`, that is a MINOR bump (Standard 04 AC-04.8). Both sides update their pins, the golden files are regenerated, and any confirmatory run that uses the contract gets a new freeze.
- A documentation-only change is a PATCH bump.
- Earlier contract versions stay in git history. Retrieve them with `git show <tag>:<path>`.
