---
id: standard-04
title: Reproducibility, Freeze Discipline & Versioning
status: draft
version: 0.1.0
applies_to: [python-projects, r-projects, polyglot-projects, confirmatory-runs, private-data-handling]
related_adrs: [ADR-0001, ADR-0004, ADR-0005]
---

# Standard 04: Reproducibility, Freeze Discipline & Versioning

## 1. Purpose & Scope

This standard defines what a freeze records, how a freeze is invalidated, how versions and tags are assigned, how confirmatory runners are structured, how environments are pinned, how worktrees are kept clean, how scripts stay portable, and how private data stays out of tracked files.

It applies to all Mode 2 work (Standard 01). It also applies to Mode 1 work whose outputs are later cited.

Normative keywords follow RFC 2119.

## 2. Desired Outcomes

- **O1.** A freeze manifest, together with the repository, is enough for a third party to re-run the confirmatory suite and get the same outputs. Results match bitwise on the same platform and statistically across platforms (Standard 02 AC-02.20).
- **O2.** Changes to frozen code cannot silently flow into a confirmatory verdict.
- **O3.** Each freeze has one version source, one runner, and one environment.
- **O4.** Scripts run on Windows PowerShell 5.1 and POSIX shells without edits, and no private data is committed.

## 3. Rationale & Project Evidence

### 3.1 A freeze must cover code, configuration, and seeds

- `hpt-axis` `prereg.sh` checks only the preregistration `.md`, the listed raw-data hashes, and the `results/` chronology. It does not check `src/`.
- `src/` was edited after freezes in `hpt-axis` inv2 (`d56ddaa`), inv3 (`e1d0de7`, `883422e`, `d327047`), and `cholesterol` `v0.4.2` (`592b495`).
- In `cholesterol`, `592b495` silently changed `stability_confirmatory_summary.csv` and `lpa_confirmatory_summary.csv` from `TRUE` to `FALSE` without updating the documentation.
- `cholesterol` `v0.4.1` preregistered `P = 28`, while code at `9e2bf9a` already used `P = 30`. Parameter counts were not frozen with the document, so the two diverged unnoticed.

### 3.2 Semantic versioning and tags

The project mandated semantic versioning (`v0.2.0`, `v0.3.0`, …). In practice, only `v0.2.0` was tagged in `cholesterol` and `hpt-axis`, and `t2d-ir` has no tags at all. Freezes were therefore identified by filenames, not by immutable references.

### 3.3 Parameterized runners

`t2d-ir` copy-forked `02_run_confirmatory_suite_v*.py` across seven versions. The cross-repository audit found 156 of 157 governance paths (`.agents/` plus `AGENTS.md`) byte-identical across the three projects, which is the same copy-paste pattern at the governance level. The Good Enough Practices guidance (Wilson et al., 2017) calls for DRY, parameterized scripts. Version-specific differences belong in configuration, and copies do not preserve them reliably.

### 3.4 Environments and sibling dependencies

- `uv` (`pyproject.toml` and `uv.lock`, Python ≥ 3.12) and `renv` (`renv.lock`, R 4.5.3) worked well in `hpt-axis` and `cholesterol`.
- In `t2d-ir`, `renv.lock` was copied over and never used. `uv run` and `uv run --no-sync` were mixed across preregistrations.
- `t2d-ir` imported `../hpt-axis/src` through `sys.path` without a pinned commit and without a declaration in `pyproject.toml`.
- The coupling contract `docs/interfaces/hpt_to_cholesterol_v050.md` referenced its consumer by local path and listed a stale producer version (`v0.2.0-dev` against `0.3.2-dev`).

### 3.5 Worktrees

Worktrees were used to isolate version work, but they were not removed after merge. `t2d-ir` retained `.worktrees/0.3.0-dev`, `.worktrees/0.4.0-dev`, and `.worktrees/0.5-dev` after their branches were merged.

### 3.6 Cross-platform scripts

`prereg.sh` needed Git Bash path normalization (commit `a9ebfbc`). Bash-only commands (`head`, `cut`, `cat`) fail under Windows PowerShell 5.1. Gates that depend on a shell script therefore fail on a standard Windows setup.

### 3.7 Private and clinical data

`hpt-axis` `data/raw/` contains a patient-level TSH/FT4 file, and `references/markdown/` contains dated notes about a personal clinical series. Both are quasi-identifiers in a repository that is otherwise shareable. The synthesis calls for a clear rule separating private clinical inputs from public repositories.

## 4. Verification & Acceptance Criteria

### 4.1 Freeze manifest

- **AC-04.1** Every Mode 2 freeze MUST be recorded in a tracked manifest, one per freeze tag (e.g., `freezes/<version>.yaml`). It MUST contain:
  1. `code`: repository name; the freeze commit SHA (40 hex characters); the tag, if any; and the list of frozen paths, which MUST include `src/`, runner scripts, and scenario files;
  2. `preregistration`: repo-relative path and SHA-256 of the preregistration document;
  3. `scenarios`: repo-relative path and SHA-256 of each scenario file, computed over LF-normalized bytes (the manifest states this convention);
  4. `data`: repo-relative path and SHA-256 of each referenced tabular input (Standard 03 AC-03.12);
  5. `seeds`: root seed(s) and the spawn scheme (Standard 02 AC-02.20);
  6. `lockfiles`: SHA-256 of `uv.lock`, and of `renv.lock` if R is executed in the freeze;
  7. `environment`: Python version, and R version if R is used;
  8. `siblings`: for each cross-repository dependency, the repository name, the exact commit SHA, and the paths used (AC-04.16).

  Example (placeholder values):

```yaml
freeze:
  version: 0.1.0
  tag: v0.1.0
  code:
    repository: example-model
    freeze_commit: "0123456789abcdef0123456789abcdef01234567"
    frozen_paths: [src/, scripts/run_confirmatory_suite.py, scenarios/]
  preregistration:
    path: preregistration/confirmatory-stage1.md
    sha256: "<64 hex>"
  scenarios:
    - path: scenarios/stage1.yaml
      sha256: "<64 hex>"
  data:
    - path: data/processed/group_b.csv
      sha256: "<64 hex>"
  seeds:
    root_entropy: 12345
    spawn_scheme: "numpy.random.SeedSequence.spawn"
    n_replicates: 1000
  lockfiles:
    uv.lock: "<64 hex>"
  environment:
    python: "3.12"
  siblings:
    - repository: hpt-axis
      commit: "<40 hex>"
      paths_used: [src/]
```

- **AC-04.2** The freeze verifier (e.g., `scripts/verify_freeze.py`) MUST recompute every hash in the manifest and MUST fail on any mismatch, any missing file, or any change to a frozen path (AC-04.4).
- **AC-04.3** The verifier MUST run from one non-interactive command, MUST run before every confirmatory run, and MUST record its output alongside the run.

### 4.2 Post-freeze invalidation

- **AC-04.4** After a freeze commit, any commit that changes a path listed in `code.frozen_paths` invalidates every confirmatory result tagged with that freeze. The check is `git diff <freeze-SHA>..HEAD -- <path>`, which MUST be empty for every frozen path. An invalidated result MUST NOT carry a `confirmatory-*` label. It MUST be re-labelled `superseded` or `exploratory-remediation` in the tracked result index.
- **AC-04.5** An invalidation MUST be resolved in one of two ways:
  - (a) revert the frozen-path change and re-verify; or
  - (b) create a new version with a new freeze manifest, a new preregistration or an amendment recorded under Standard 01 AC-01.9, and a fresh confirmatory run.

  Hand-editing a result file or summary CSV to match new code is forbidden. Results are regenerated by the runner.
- **AC-04.6** Confirmatory summary files (e.g., `*_confirmatory_summary.csv`) and verdict tables MUST be generated by the runner. When code changes, they MUST be regenerated, not edited. A change in a verdict value with no matching preregistration amendment MUST fail the check (the `592b495` pattern).
- **AC-04.7** A freeze tag MUST NOT be moved or re-pointed. If a tag is wrong, create a new version.

### 4.3 Versioning

- **AC-04.8** Versions MUST follow Semantic Versioning 2.0.0. While the major version is `0`, any change that alters a frozen output, criterion, or interface is a MINOR bump. A PATCH bump is reserved for changes that alter no frozen output.
- **AC-04.9** Each freeze commit MUST carry an annotated git tag `vX.Y.Z`, and that tag MUST match `freeze.version` in the manifest.
- **AC-04.10** A single version source MUST exist: `[project] version` in `pyproject.toml` for Python projects. Every other version string (Quarto metadata, R `DESCRIPTION`, preregistration titles, and filenames) MUST be generated from that source, or checked against it by the verifier.

### 4.4 Parameterized runners

- **AC-04.11** Each project MUST have one confirmatory runner per model family (e.g., `scripts/run_confirmatory_suite.py`) that takes the scenario file as input (`--scenario <path>`). Version-specific differences MUST be expressed in the scenario file or in a reviewable git diff, not in a copied script.
- **AC-04.12** A tracked file in `scripts/` whose name matches `run_*_v<digit>*` or `*_v<digit>*.py` MUST fail the verifier. Earlier runner versions are retrieved with `git show <tag>:<path>`.
- **AC-04.13** The runner MUST write its outputs to a directory named by freeze tag. It MUST also write a run log containing its own code SHA, the scenario hash, and the seeds used.

### 4.5 Environments

- **AC-04.14** Confirmatory runs MUST be launched with `uv run` after `uv sync --locked`. The `--locked` flag makes the sync fail if `uv.lock` is stale. `uv run --no-sync` MUST NOT be used in confirmatory runs, because it skips environment synchronization and can execute against an out-of-date environment.
- **AC-04.15** `renv.lock` MUST be present only when the freeze executes R code. The manifest MUST record its hash and the R version. If `renv.lock` is present and the freeze contains no R entrypoint, the verifier MUST fail, and the file MUST be removed.
- **AC-04.16** Confirmatory code MUST NOT import sibling-repository code through relative paths or `sys.path` manipulation (for example, `../<repo>/src`). A sibling dependency MUST be declared in `pyproject.toml` as a git source pinned to a commit (for example, `rev` set to a commit SHA in `[tool.uv.sources]`), or vendored at a recorded SHA. The sibling commit SHA MUST appear in the freeze manifest. Interface documents (Standard 06) MUST name the producer's version and commit.

### 4.6 Worktrees and tags

- **AC-04.17** A worktree MUST be removed after its branch is merged: `git worktree remove <path>`, then `git worktree prune`. The verifier MUST report any worktree whose branch is already merged into the default branch (parsing `git worktree list --porcelain`).
- **AC-04.18** Worktree directories MUST be named after the version or branch they hold, so stale ones can be identified.
- **AC-04.19** A freeze tag MUST NOT be created while the working tree has uncommitted changes. The verifier MUST check that `git status --porcelain` is empty at the freeze commit.

### 4.7 Cross-platform scripts

- **AC-04.20** Scripts required by a freeze or verification gate (verifier, runners, data checks) MUST be Python 3.12 or later. They MUST run unmodified on Windows PowerShell 5.1 and on POSIX shells. A shell wrapper MAY exist for convenience but MUST NOT be the only way to run a gate.
- **AC-04.21** Documented commands MUST NOT depend on bash-only utilities (`head`, `cut`, `cat`, `sed`, `awk`, `grep`, `tr`, process substitution). Use Python for file manipulation.
- **AC-04.22** Scripts MUST build paths with `pathlib` relative to the repository root. They MUST NOT hard-code path separators or absolute paths. They MUST read and write text with explicit UTF-8 encoding.
- **AC-04.23** Hashing MUST use Python `hashlib` with streamed reads, not platform-specific utilities.

### 4.8 Private and clinical data

- **AC-04.24** Patient-level and individual-level data MUST NOT be committed to a tracked location. Such data lives in a gitignored directory (e.g., `data/private/`) or outside the repository, optionally encrypted at rest. Tracked manifests contain only SHA-256 digests, row counts, and aggregate summaries.
- **AC-04.25** Tracked files (code, docs, reports, reference notes, provenance) MUST NOT contain quasi-identifiers that tie an individual to a time series: exact dates of individual measurements, dates of birth, record numbers, or date-stamped filenames for notes about an individual. The verifier MUST fail on:
  - any absolute home-directory path in a tracked file, meaning a Windows user-profile prefix or a POSIX home-directory prefix;
  - any ISO-style date in a file name under `data/` or `references/` unless the file is public literature whose manifest entry carries a DOI or PMID.
- **AC-04.26** If individual-level data is committed by mistake, it MUST be removed from the working tree and an incident note with no personal content MUST be recorded. Credential rotation and any history rewrite are decided by the scientist.
- **AC-04.27** Raw data directories (e.g., `data/raw/`) MUST be immutable. Corrections go into derived files produced by a tracked script.
- **AC-04.28** Generated artifacts (rendered HTML, `_output/`, Quarto `_freeze/` caches) MUST be gitignored. The `_freeze/` ignore rule MUST be identical across projects.

## 5. Non-Goals & Anti-Patterns

**Non-goals**

- Mandating containers or Nix. Lockfiles and freeze manifests are the baseline. Containers MAY be added per project.
- Mandating XML, SBML, or SED-ML serialization of scripts.
- An institutional change-control board or sign-off process.
- Rewriting git history by default. History rewrites are a scientist's decision (AC-04.26).

**Anti-patterns**

- A freeze that checks only the preregistration document and raw-data hashes (`hpt-axis` `prereg.sh`).
- Editing `src/` after freezing and continuing to report the frozen verdict.
- Silent verdict changes in summary CSVs (`cholesterol` `592b495`).
- Copy-forking runner scripts per version (`t2d-ir` `02_run_confirmatory_suite_v*.py`).
- Keeping an unused `renv.lock`.
- Running confirmatory code with `uv run --no-sync`.
- Importing sibling code through `sys.path` with no pinned commit.
- Creating freeze tags without a manifest, or tagging only the first version.
- Leaving merged worktrees in place.
- Gates that run only under Git Bash or other bash-only tools.
- Using a git blob hash as a data checksum.
- Committing an individual's time series, or naming notes about an individual with dates.
- Moving or re-pointing a freeze tag to make a failed run look like a pass.
