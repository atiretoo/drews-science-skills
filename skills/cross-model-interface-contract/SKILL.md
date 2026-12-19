---
name: cross-model-interface-contract
description: "Implements Standard 06 for values passed between models. Use to write one interface contract per producer and consumer pair, declare units and ranges, record coupling-function provenance, test reference invariants across profiles with golden files, generate JSON export manifests with the producer commit SHA, and pin the consumer to that commit."
metadata:
  version: "0.1.0"
---

# Cross-Model Interface Contract

Runbook for `standards/06-cross-model-interfaces.md`. The standard holds the normative text. This file gives the steps. AC numbers refer to the standard.

## When to use

- A producer model exports a value that a consumer model reads: a forcing, a fold-multiplier, a feedback term, or a coupling strength.
- A coupling function, export schema, or normalization changes.
- A consumer imports producer code, or is about to.

## Step 1: One contract per pair

- Path: `docs/interfaces/<producer>_to_<consumer>.md`, in the consumer or a shared repository (AC-06.1). Two contracts for one pair must not coexist.
- Start from `templates/interface-contract.md`.
- The contract needs these sections, in this order (AC-06.2):
  1. scope and the quantities exported;
  2. producer: repository, version, and the commit SHA of the export it documents;
  3. consumer: repository and the commit SHA the consumer is pinned to;
  4. schema table;
  5. coupling functions and their provenance;
  6. invariants and their golden-file tests;
  7. export manifest path and normalization;
  8. changelog.
- Status is `draft` or `active`. Only an `active` contract can be cited in a Mode 2 freeze (AC-06.4, Standard 04 AC-04.1).
- Versioning follows Standard 04 AC-04.8. While the major version is `0`, any interface change is a MINOR bump. Removing, renaming, or changing the units of a field, or changing the meaning of a coupling function, is an interface change and goes in the changelog with the producer commit. A documentation-only change is a PATCH bump (AC-06.3).

## Step 2: Schema and units

Every field declares `units`, a valid `range` in those units, and, for a fold-multiplier, the reference value (AC-06.5, AC-06.6, AC-06.9). Dimensionless quantities use `[-]`.

```yaml
interface:
  producer: {repository: "<producer-repo>", version: "<x.y.z>", commit: "<40-hex commit>"}
  consumer: {repository: "<consumer-repo>", commit: "<40-hex commit>"}
  fields:
    - name: "<field name>"
      meaning: "<what the value multiplies or drives>"
      units: "[-]"
      range: ["<min>", "<max>"]        # bounds in units, justified in the contract
      reference_value: "<reference input>"
```

- The consumer rejects an out-of-range value with an error. It never clips silently (AC-06.6, Standard 02 AC-02.3). If a clamp is used, log it and report the count of clamped values.
- A field without units fails verification (AC-06.5).

## Step 3: Coupling-function provenance and bounded forms

For each coupling function `f_k`, record (AC-06.7):

- its symbol and equation;
- its bounds and the justification for them;
- its source: a Standard 03 DOI or PMID, or a calibration dataset ID;
- its status: `verified`, `calibrated`, or `assumed` (Standard 03 §4.2);
- the commit that introduced it.

Implementation rules (AC-06.8):

- Bounded forms such as Hill functions use the overflow-safe split forms in Standard 02 AC-02.3.
- Polynomial fits are evaluated only inside their fitted interval. Outside it, raise an error, or clamp with a logged flag and report the flag count.

## Step 4: Reference invariants and golden files

Each coupling function must satisfy its reference invariant for every profile the contract declares. For example, the fold-multiplier at the reference input equals `1` [-] for every sex and baseline combination (AC-06.9).

Procedure:

1. Declare the invariant and every profile in the contract.
2. For each profile, write a golden file with the expected value at the reference input. Keep the files in a `tests/golden/` directory of the repository that owns the test.
3. Assert `|f_k(reference) - expected| <= tol`, with `tol` stated in `[-]` in the contract.
4. Record each golden file's SHA-256 in the contract, and compare it on every verification run.
5. Regenerate a golden file only when the coupling function changes. Record the regeneration in the changelog (AC-06.10). A failing golden test with no changelog entry fails verification. Never edit a golden file to make a test pass.

Test shape (illustrative; not executed in this change):

```python
import json
from pathlib import Path

import pytest

from <producer_package>.coupling import f_k  # imported from the pinned producer, see Step 6

GOLDEN_DIR = Path(__file__).parent / "golden"
TOL = 1e-9  # [-], as declared in the contract


@pytest.mark.parametrize("path", sorted(GOLDEN_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_reference_invariant(path):
    golden = json.loads(path.read_text(encoding="utf-8"))
    value = f_k(golden["reference_input"], **golden["profile"])
    assert abs(value - golden["expected"]) <= TOL
```

## Step 5: Export manifest

The producer's script writes the manifest. Hand-written manifests are not allowed (AC-06.13). Its reference location is `results/<run>/exports/<name>/*.json` in the producer repository.

Required content (AC-06.11):

```json
{
  "export_schema_version": "<x.y>",
  "producer": {"repository": "<producer-repo>", "version": "<x.y.z>", "commit": "<40-hex commit>"},
  "generated_by": "<exact command that wrote this file>",
  "fields": [{"name": "<field>", "units": "[-]", "range": ["<min>", "<max>"]}],
  "files": [{"path": "<path relative to this manifest>", "sha256": "<64 hex>"}]
}
```

- No wall-clock timestamp (AC-06.12). The commit SHA identifies the export.
- `producer.commit` is a git SHA. `files[].sha256` is a SHA-256 data digest. Never mix the two (Standard 03 AC-03.13).

## Step 6: Consumer pinning

- No `sys.path` manipulation, relative imports, or local absolute paths to producer code (AC-06.14).
- Declare the producer as a git source pinned to a commit SHA, in the consumer's `pyproject.toml`:

```toml
[project]
dependencies = ["<producer-package>"]

[tool.uv.sources]
<producer-package> = { git = "<producer repository URL>", rev = "<40-hex commit>" }
```

- The pinned SHA appears in the consumer's freeze manifest (AC-06.15, Standard 04 AC-04.1 item 8).
- The loader compares the manifest's producer commit with the pinned SHA, and fails on a mismatch (AC-06.16). It should also check each file digest:

```python
import hashlib
import json
from pathlib import Path

PINNED_PRODUCER_COMMIT = "<40-hex commit, identical to the uv source rev>"


def load_export(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["producer"]["commit"] != PINNED_PRODUCER_COMMIT:
        raise RuntimeError("export was produced at a different producer commit than the pinned one")
    for entry in manifest["files"]:
        data = (manifest_path.parent / entry["path"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise RuntimeError(f"checksum mismatch for {entry['path']}")
    return manifest
```

- Contracts name repositories and commit SHAs, never local paths. A home-directory prefix in any contract fails verification (AC-06.17, Standard 04 AC-04.25).

## Step 7: Normalization sensitivity

Coupling strength can change with normalization alone, even when the model structure does not change. A contract that does not record normalization hides that change (Standard 06 §3.3).

- Declare each normalization formula in the contract, with every scale and power in it (AC-06.18).
- For every normalization variant in use, report a strength summary such as `max|L|`, with units. Recompute the summary when the normalization changes (AC-06.19).
- A change in the summary above the declared threshold between versions goes in the changelog. If a frozen result depends on that coupling, handle it as a deviation under Standard 01 AC-01.7 (AC-06.20).
- Keep a regression test that re-runs each recorded normalization and reproduces the recorded summary values within the declared tolerance. The recorded values and the test are defined in Standard 06 AC-06.21. A test that does not reproduce them fails.
- If the consumer re-implements a coupling in another language, the parity canary in Standard 02 AC-02.13 covers it (AC-06.22).

## Verifier checklist

The verifier must fail on each condition below. This skill describes the checks. It does not add a verifier script.

| Condition | AC |
| :--- | :--- |
| Two contracts for one producer and consumer pair | AC-06.1 |
| A required section is missing | AC-06.2 |
| Contract status is not `draft` or `active`, or a `draft` contract is cited in a Mode 2 freeze | AC-06.4 |
| Field without units, or a fold-multiplier without `[-]` | AC-06.5 |
| Field without a declared range | AC-06.6 |
| Golden-file test failing with no changelog entry | AC-06.10 |
| Golden-file SHA-256 differs from the value recorded in the contract | AC-06.9 |
| Manifest with a wall-clock timestamp, a missing field, or a git SHA in a digest field | AC-06.11, AC-06.12 |
| Import of producer code by relative path, `sys.path`, or local path | AC-06.14 |
| Consumer `rev` differs from the manifest producer commit | AC-06.16 |
| Local path or home-directory prefix in a contract | AC-06.17 |
| Normalization undeclared, or strength summary missing for a variant | AC-06.18, AC-06.19 |

## Anti-patterns

- `sys.path.insert` of a sibling repository's `src` directory, or any other local import.
- A contract that names its producer or consumer by local absolute path.
- A contract whose producer version lags the producer repository.
- A coupling field without units, or a fold-multiplier without `[-]`.
- Clipping a coupling silently when its input leaves the fitted range.
- Editing a golden file to make a failing invariant pass.
- Hand-writing an export manifest, or adding a timestamp to it.
- Changing a normalization in a patch release, with no changelog entry and no strength summary.
- Citing a coupling strength without its normalization.

## Related files

- `standards/06-cross-model-interfaces.md`: normative text.
- `standards/04-reproducibility-and-versioning.md`: freezes, versioning, pinning.
- `standards/02-verification-sensitivity-and-dynamical-analysis.md`: overflow-safe forms, parity canaries.
- `standards/03-parameter-provenance-and-calibration.md`: provenance fields for coupling functions.
- `templates/interface-contract.md`: starter contract.
- `skills/parameter-provenance-and-errata-audit/SKILL.md`: SHA-256 digest rules.
