---
name: mechanistic-prereg-and-freeze
description: Runbook for Mode 2 confirmatory runs of mechanistic ODE and stochastic models. Covers the preregistration, scenario YAML hashing, the freeze commit, and the dss verify-freeze manifest and audit commands that detect src/ drift, input CSV tampering, scenario edits, and missing Mode 2 seeds. Use before any confirmatory run, before citing confirmatory results, or when auditing an existing freeze.
metadata:
  version: "0.2.0"
---

# Mechanistic preregistration and freeze

Use this runbook to take a model from a frozen preregistration to a verified, auditable confirmatory run. It applies the rules in:

- `standards/01-modeling-lifecycle.md`: commit order (AC-01.4), Stage-1 primacy (AC-01.6), deviations (AC-01.7, AC-01.9), red-team (AC-01.14).
- `standards/04-reproducibility-and-versioning.md`: freeze manifest (AC-04.1), verifier (AC-04.2, AC-04.3), post-freeze invalidation (AC-04.4, AC-04.5), tags (AC-04.7, AC-04.9), environments (AC-04.14), private data (AC-04.25).
- `standards/08-repository-structure-and-migration.md`: canonical paths for `docs/investigations/<inv_id>/`, `scenarios/<scenario_id>/scenario.yaml`, `freezes/<inv_or_tag>.json`, and package CLI runners.

Start from the templates, do not write from memory:

- `templates/simulation-preregistration.md`
- `templates/scenario-config.yaml`

Mode 1 work (building, tuning, debugging) does not use this runbook. Its outputs stay `exploratory`.

## 1. Preconditions

1. Context of Use is written: question, QoIs with units, regime, acceptable error, and risk tier (AC-01.1).
2. For Risk Tier 2 or 3, the scientist's domain-assumption sign-off is a committed note (AC-01.13). The agent does not sign off for the scientist.
3. The repository is a git repository. `src/` is committed and clean. Check with `git status --porcelain -- src`, which must print nothing.
4. `uv.lock` is committed and current, so `uv sync --locked` succeeds.

## 2. Freeze sequence

Each step is committed before the next begins (AC-01.4).

1. **Preregistration commit.** Create `docs/investigations/<inv_id>/preregistration.md` from `templates/simulation-preregistration.md`. Fill in every QoI, criterion, threshold, and units field. Keep the mandated metrics from `AGENTS.md` as criteria (AC-02.12). Commit it by itself.
2. **Scenario and runner commit (the freeze commit).** Create `scenarios/<scenario_id>/scenario.yaml` from `templates/scenario-config.yaml` with `mode: 2`, an integer `rng_seed`, `freeze_tag` set to the version, and an `sha256` for every input CSV. Commit the scenario, the confirmatory runner (`src/<pkg>/workflows/` for Python, or `scripts/` for R), and any data that the scenario references. The `src/` tree must match what you intend to freeze.
3. **Manifest.** Run `dss verify-freeze manifest` against the freeze commit. Its output is ignored by git until step 4.

   ```powershell
   dss verify-freeze manifest `
     --scenario scenarios/<scenario_id>/scenario.yaml `
     --prereg docs/investigations/<inv_id>/preregistration.md `
     --model-doc model_doc.yaml `
     --lockfile uv.lock `
     --check-pii `
     --out freezes/<inv_or_tag>.json
   ```

   For R freezes where R is executed, pass `--lockfile renv.lock` (Standard 04 AC-04.15). If a declared CSV `sha256` is wrong, the `[csv-sha256]` line prints the value found on disk. Correct the scenario, commit that change, and rerun from step 2. A wrong hash is not a reason to skip the check.
4. **Manifest commit.** Commit `freezes/<inv_or_tag>.json`. This commit touches no `src/` path, so the audit still passes.
5. **Annotated tag.** Tag the freeze commit from step 2, not the manifest commit. The tag must match the manifest version (AC-04.9):

   ```powershell
   git tag -a <version> <freeze-sha> -m "Freeze <version>"
   ```

   Never move or re-point an existing tag. If a tag is wrong, create a new version (AC-04.7).

## 3. Audit before every confirmatory run

```powershell
dss verify-freeze audit --manifest freezes/<inv_or_tag>.json
```

Exit code 0 means every check passed. Exit code 1 means one or more `FAIL` lines were printed. Exit code 2 means a usage or environment error, such as no git on PATH or a malformed manifest. Stop on any non-zero exit.

Run the confirmatory runner only after a passing audit. Use the project's single parameterized runner (AC-04.11, Standard 08 AC-08.10), not a versioned copy:

```powershell
# Python project (runner in src/<pkg>/workflows/)
uv sync --locked
uv run <pkg-cli> --scenario scenarios/<scenario_id>/scenario.yaml

# R or polyglot R runner (runner in scripts/)
Rscript <r-runner> --scenario scenarios/<scenario_id>/scenario.yaml
```

Never use `uv run --no-sync` for confirmatory runs (AC-04.14). Save the audit output next to the run outputs. Run the audit again before citing the results.

## 4. Changes after a freeze

The audit exits 1 for any post-freeze change. Resolve it in one of two ways (AC-04.5):

- **Revert.** Undo the frozen-path change and rerun the audit.
- **New version.** Create a new version with a new manifest, a new preregistration or an amendment recorded under AC-01.9, and a fresh confirmatory run.

Do not hand-edit a manifest, a result file, or a summary CSV to make a check pass. Results come from the runner.

Any change to a criterion, threshold, horizon, parameter, dataset, or code after a Stage-1 verdict is a deviation. A run with at least one deviation is labelled `exploratory-remediation`, whatever its outcome (AC-01.7). Record deviations in the `Prior Outcome & Deviation` section (AC-01.9). Stage-1 stays the headline verdict (AC-01.6).

## 5. Verifier reference

CLI: `dss verify-freeze` (backed by the bundled `verify_freeze` module). It needs Python 3.9 or later and `git` on PATH. It makes no shell calls, so it runs the same way in Windows PowerShell 5.1 and POSIX shells. (The repository's own Python code still targets `>=3.12`; Standard 08 AC-08.15 and AC-08.16.)

| Subcommand | Required | Optional | Behavior |
| :--- | :--- | :--- | :--- |
| `manifest` | `--scenario` | `--prereg`, `--model-doc`, `--lockfile`, `--out`, `--repo`, `--check-pii` | Records HEAD, the `src/` tree SHA, and LF-normalized hashes of the scenario, preregistration, model doc, and lockfile. Records raw-byte hashes of each input CSV. Refuses to write on any failure. Without `--out`, prints the JSON to stdout. |
| `audit` | `--manifest` | `--repo` | Recomputes every hash on disk. Checks `src/` against git history. Checks the Mode 2 seed. Exits 1 with one `FAIL` line per failure. |

Hashing rules:

- Scenario, preregistration, model doc, and lockfile: LF-normalized bytes, so Git autocrlf differences do not change the hash.
- Input CSVs: exact stored bytes (Standard 03 AC-03.12).
- Hashing streams in chunks (AC-04.23).

Check tags in `FAIL` lines:

| Tag | Meaning |
| :--- | :--- |
| `[csv-sha256]`, `[csv-missing]` | An input CSV changed or is missing. |
| `[scenario-sha256]`, `[prereg-sha256]`, `[model-doc-sha256]`, `[lockfile-sha256]` (and `-missing`) | A recorded text file changed or is missing. |
| `[src-dirty]` | Uncommitted or untracked changes under `src/`. |
| `[src-changed]` | Commits touched `src/` after the frozen commit. |
| `[src-tree]` | The `src/` tree no longer matches the manifest. |
| `[freeze-commit]` | The frozen SHA is not in this history, or is not an ancestor of HEAD. |
| `[rng-seed]` | A Mode 2 scenario or manifest has no integer `rng_seed` (AC-02.20). |
| `[pii-home-path]`, `[pii-iso-date]` | `--check-pii` found a home-directory path prefix, or an ISO date in a `data/` or `references/` file name (AC-04.25). The offending value is not echoed. |

## 6. Known limits

- The manifest is JSON, written to `freezes/<inv_or_tag>.json`. Standard 04 AC-04.1 shows an illustrative YAML schema with more fields. This verifier records the subset above. It does not yet record `environment`, `siblings` (AC-04.16), `seeds.spawn_scheme`, or the Python version.
- The audit does not hash runner scripts or other frozen paths outside `src/` (AC-04.1 item 1). Hash them separately, or extend the manifest, before relying on a freeze that depends on them.
- `--check-pii` scans only the files it is given and the input file names. It is not a repository-wide scan. AC-04.25 requires a repository-wide scan of tracked files, which needs a separate gate.
- The audit does not verify that the tag exists or matches the version. Check it with `git tag --list <version>`.
- The red-team review (AC-01.14) happens in a fresh agent session that did not write the model code. It is outside this skill.
