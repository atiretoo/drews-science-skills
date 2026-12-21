---
id: standard-08
title: Science Repository Layout, Legacy Migration & Project Scaffolding
status: draft
version: 0.2.0
applies_to: [python-projects, r-projects, polyglot-projects, single-study-projects, multi-investigation-projects, legacy-migration]
related_adrs: [ADR-0001, ADR-0004, ADR-0005, ADR-0007]
---

# Standard 08: Science Repository Layout, Legacy Migration & Project Scaffolding

## 1. Purpose & Scope

This standard defines one canonical directory layout for a science repository. A science repository holds one model project: its code, scenarios, freeze manifests, documentation, literature, and results. It also defines the protocol for moving a legacy repository that vendors `.agents/` workflow copies onto this layout.

**In scope:** Python repositories (`pyproject.toml`, `src/<pkg>/cli.py`, `src/<pkg>/workflows/`), R repositories (`DESCRIPTION`, `renv.lock`, `R/` or `src/r/`), and polyglot Python, R, and Quarto repositories. Both single-study and multi-investigation projects are covered. The layout also covers the root project browser, the Quarto configuration, and the migration of a legacy repository.

**Out of scope (defined elsewhere):** verification checks (Standard 02), parameter provenance and the calibration and validation ledger (Standard 03), freeze mechanics and versioning (Standard 04), documentation content and atlases (Standard 05), interface contracts (Standard 06), and manuscript rules (Standard 07). This standard states where those artifacts live. It does not repeat their rules.

Normative keywords follow RFC 2119: **MUST**, **SHOULD**, **MAY**.

**Definitions**

- **Science repository:** a git repository that holds one model project.
- **Investigation (`inv_id`):** one question the project answers, with its own preregistration, freeze, and results. A single-study project has one investigation.
- **Tag:** a freeze version `vX.Y.Z` (Standard 04 AC-04.9).
- **`dss`:** the command-line interface installed from the `drews-science-skills` user bundle. It provides `dss verify-freeze`, `dss extract-narrative`, `dss check-symbols`, and `dss export-symbols`. It runs on Python 3.9 or later.
- **User bundle:** the `drews-science-skills` standards, decisions, skills, and templates, installed once at user level. Projects reference it by name and do not copy it.
- **Legacy repository:** a repository that vendors `.agents/` workflow copies or a bespoke copy of the router.
- **Atomic 5-Step Legacy Migration Protocol:** the sequence in AC-08.24.

## 2. Desired Outcomes

- **O1.** A reader who opens any science repository finds the same top-level structure, the same freeze location, and the same documentation entry point.
- **O2.** Governance lives once, in the user bundle. A project carries facts (its model, scenarios, freezes, and results), not copies of rules.
- **O3.** A legacy repository moves to this layout in one reviewable commit, and a fresh clone proves the result.
- **O4.** Generated HTML and private data never enter git. Each rendered page sits beside its source so a reviewer can find it.

## 3. Rationale & Project Evidence

### 3.1 Vendored governance copies

- Decision 0001 records 157 unique tracked paths under `.agents/` plus `AGENTS.md` across `cholesterol`, `hpt-axis`, and `t2d-ir`. Of these, 156 were byte-identical. Every defect in the copied governance reached every repository.
- The `model_symbols.csv` rule was introduced in `cholesterol` at commit `40a4f49`. The file stayed a 55-byte header-only stub, while `hpt-axis` and `t2d-ir` filled theirs (`research/01` §1). A rule with no checker drifts, so this standard moves the checked registry into `model_doc.yaml` (Standard 05 §4.3).

### 3.2 Scattered and unpinned freezes

- `hpt-axis` `prereg.sh` checked a preregistration document and raw-data hashes, but not `src/` (Standard 04 §3.1).
- `t2d-ir` copy-forked confirmatory runners across seven versions (Standard 04 §3.3).
- Most projects produced no annotated freeze tags. Freezes were identified by filename only (Standard 04 §3.2).
- Rendered HTML was tracked in some repositories, and `_freeze/` was ignored inconsistently (Standard 05 §3.5).

### 3.3 Private data and reviews in the wrong place

- `hpt-axis` `data/raw/` contains a patient-level series, and `references/markdown/` contains dated notes about one person (Standard 04 §3.7).
- The `cholesterol` red-team findings F-01 to F-08 were not archived (Standard 05 §3.6). Agent-written reviews stored among literature cannot be audited as reviews.

### 3.4 Why one layout

A single layout gives each path exactly one meaning. A verifier can then check the layout instead of guessing it. The same layout also makes migration possible in one commit, because the target is known in advance.

### 3.5 Why a single CLI

Scripts copied into each project drift (Standard 04 §3.3). One CLI, installed once and versioned, can be called from every project's `AGENTS.md`, skills, and templates. `dss` declares Python 3.9 or later so that it can run in older user environments. New Python modeling repositories still target Python 3.12 (Standard 04 AC-04.20).

## 4. Verification & Acceptance Criteria

### 4.1 Canonical layout

Python project. Remove the rows that do not apply to the project's languages; R and polyglot differences follow the list below the tree.

```text
<repo>/
  AGENTS.md                       # project facts only, 40-60 lines (AC-08.2)
  README.md
  index.qmd                       # project browser; renders in place to index.html (AC-08.4)
  _quarto.yml                     # project type default, no output-dir (AC-08.4)
  model_doc.yaml                  # symbol registry and model structure (Standard 05 §4.2-§4.3)
  .gitignore                      # from templates/project-gitignore (AC-08.5)
  pyproject.toml                  # [project] version is the single source (Standard 04 AC-04.10)
  uv.lock
  scenarios/
    provenance/
      parameters.yaml             # parameter provenance (Standard 03 §4.2)
      datasets.yaml               # calibration and validation ledger (Standard 03 AC-03.17)
      errata-audit.md             # pre-implementation errata audit (Standard 03 AC-03.1)
      checksums.sha256            # SHA-256 of referenced tabular inputs (Standard 03 AC-03.12)
    <scenario_id>/
      scenario.yaml               # one folder per scenario (Standard 04 AC-04.11)
  freezes/
    <inv_or_tag>.json             # freeze manifest (Standard 04 AC-04.1)
  data/
    raw/                          # immutable (Standard 04 AC-04.27)
    derived/                      # written by tracked scripts or runners only
    private/                      # gitignored (Standard 04 AC-04.24)
  src/
    <pkg>/
      __init__.py
      cli.py                      # package CLI, exposed as the <pkg-cli> entry point
      workflows/                  # confirmatory runners, one per model family
      <model_modules>.py          # boundary functions and literal symbol declarations
  docs/
    model-card.md                 # Tier 1 model card (Standard 05 AC-05.1)
    decisions/                    # project MADR records: 0000-template.md, 0001-*.md
    atlases/                      # atlas.qmd and atlas-v0.x.qmd snapshots
    investigations/<inv_id>/      # preregistration, sign-off notes, reports
    interfaces/                   # cross-model contracts (Standard 06)
    manuscript/                   # manuscript sources (Standard 07)
  references/
    pdfs/                         # external literature only
    markdown/                     # external literature only
  results/
    <inv_id_or_tag>/              # runner outputs (Standard 04 AC-04.13)
  reviews/
    red-team/                     # archived red-team reviews (Standard 05 AC-05.25)
  tests/
```

- **R project.** Replace `pyproject.toml`, `uv.lock`, and `src/<pkg>/` with `DESCRIPTION`, and `renv.lock` only when the freeze executes R (Standard 04 AC-04.15). R code lives in `R/`. The R runner lives in `scripts/`.
- **Polyglot project.** Keep the Python files above, and add `DESCRIPTION` with R code in `src/r/`. The R runner lives in `scripts/`. A repository uses one R code location: `R/` or `src/r/`.

**Requirements**

- **AC-08.1 One path per artifact.** Each artifact class named in §4.1 MUST live at exactly one path. A repository MUST NOT keep a second copy of the same artifact in another location.
- **AC-08.2 Lean project AGENTS.md.** `AGENTS.md` MUST contain 40 to 60 lines of project facts: model family, version, Context of Use, units and equilibrium type, verification commands, local boundaries, and project-specific rules. It MUST name the `drews-science-skills` router by name, not by path. It MUST NOT contain a `.agents/` path or any absolute path.
- **AC-08.3 Root files.** The repository root MUST contain `AGENTS.md`, `README.md`, `index.qmd`, `_quarto.yml`, `model_doc.yaml`, and `.gitignore`, plus the language manifest: `pyproject.toml` with `uv.lock` for Python, or `DESCRIPTION` for R, with `renv.lock` only when the freeze executes R.
- **AC-08.4 In-place HTML rendering.** `_quarto.yml` MUST declare `project: type: default` and `format: html: embed-resources: true`. It MUST NOT declare `output-dir`. Every rendered `.html` MUST sit beside its `.qmd` or `.md` source. `index.qmd` MUST render in place to the root `index.html` and MUST link to the applicable project entry points in `templates/project-index.qmd`.
- **AC-08.5 Ignore rules.** `.gitignore` MUST contain every rule in `templates/project-gitignore`. It MUST NOT ignore `freezes/`, `scenarios/`, `results/`, `docs/`, `references/`, `reviews/`, or `tests/`.
- **AC-08.6 Scenarios and provenance.** Parameter provenance and the dataset ledger MUST live in `scenarios/provenance/` (`parameters.yaml`, `datasets.yaml`, `errata-audit.md`). Each scenario MUST live in its own folder as `scenarios/<scenario_id>/scenario.yaml`. A scenario file MUST NOT sit directly under `scenarios/`.
- **AC-08.7 Freeze manifests.** Each investigation or tag MUST have one manifest, `freezes/<inv_or_tag>.json`, written by `dss verify-freeze manifest` (Standard 04 AC-04.1). A manifest MUST NOT be edited by hand.
- **AC-08.8 Data directories.** `data/raw/` MUST be immutable (Standard 04 AC-04.27). `data/derived/` MUST hold only outputs of tracked scripts or runners. `data/private/` MUST be gitignored, and no file under it MUST be tracked (Standard 04 AC-04.24).
- **AC-08.9 Source layout.** A Python package MUST expose its CLI from `src/<pkg>/cli.py` as a `[project.scripts]` entry point. Confirmatory runners MUST live in `src/<pkg>/workflows/`. R code MUST live in `R/` or `src/r/`, but not both. R runners MUST live in `scripts/`.
- **AC-08.10 Runner invocation.** Python confirmatory runs MUST be launched as `uv run <pkg-cli> --scenario scenarios/<scenario_id>/scenario.yaml`. R confirmatory runs MUST be launched as `Rscript <r-runner> --scenario scenarios/<scenario_id>/scenario.yaml`, where `<r-runner>` is the runner named in the preregistration. Version-specific copies of a runner MUST NOT exist (Standard 04 AC-04.11 and AC-04.12).
- **AC-08.11 Documentation folders.** `docs/` MUST hold `model-card.md`, `decisions/`, `atlases/`, `investigations/<inv_id>/`, `interfaces/`, and `manuscript/`. `docs/decisions/` MUST contain `0000-template.md` and numbered project records. Bundle-level decision records MUST NOT be copied into a project.
- **AC-08.12 References.** `references/pdfs/` and `references/markdown/` MUST hold external literature and retrieval records only (Standard 03 AC-03.3).
- **AC-08.13 Results and reviews.** `results/<inv_id_or_tag>/` MUST be written by runners only (Standard 04 AC-04.6 and AC-04.13). `reviews/red-team/` MUST hold archived red-team reviews, named with the release version and the freeze commit (Standard 05 AC-05.25).
- **AC-08.14 Tests.** `tests/` MUST hold the checks that run on sources (Standard 05 AC-05.24). They MUST NOT run on rendered HTML.

### 4.2 Python version floors

- **AC-08.15 Project floor.** A new Python modeling repository MUST declare `requires-python = ">=3.12"` in `pyproject.toml` (Standard 04 AC-04.20).
- **AC-08.16 dss floor.** The `dss` CLI declares `>=3.9`. That floor MUST NOT be used as a reason to lower a project's own floor.

### 4.3 Single-study and multi-investigation projects

- **AC-08.17 Single study.** A single-study project MUST use one `docs/investigations/<inv_id>/` folder, one `results/<tag>/` folder per freeze, and freeze manifests named `freezes/<tag>.json`.
- **AC-08.18 Multi-investigation.** A multi-investigation project MUST use one `docs/investigations/<inv_id>/` folder per investigation, one manifest per investigation at `freezes/<inv_id>.json`, and results under `results/<inv_id>/`. Freeze tags remain global version identifiers. Each manifest MUST record the tag it freezes.

### 4.4 Governance copies

- **AC-08.19 No `.agents/` workflow copies.** A science repository MUST NOT track any `.agents/` path. This includes vendored copies, symbolic links, directory junctions, and subtree or submodule mounts of the bundle.
- **AC-08.20 No `.agents/` references.** No tracked file in a science repository MUST reference `.agents/`, including `AGENTS.md`, `README.md`, `docs/`, and `scenarios/`.
- **AC-08.21 No hiding.** `.git/info/exclude` and `.gitignore` MUST NOT list `.agents/`. Ignoring a copy does not remove it.
- **AC-08.22 No copied governance.** A project MUST NOT copy bundle skills, rules, standards, or decision records into the repository. The only bundle files a project carries are the templates that its own §4.1 files instantiate.
- **AC-08.23 Reviews are not references.** Agent-authored critiques, red-team reviews, and run reports MUST NOT be stored in `references/` (Standard 03 AC-03.3). They belong in `reviews/red-team/` or `docs/investigations/<inv_id>/`.

### 4.5 Atomic 5-Step Legacy Migration Protocol

- **AC-08.24 Order.** A legacy repository MUST migrate in the five steps below, in order. Each step's output MUST be recorded before the next step begins.
  1. **Tag the legacy state.** Create an annotated tag `legacy-pre-dss` on the current HEAD. The tag is never moved (Standard 04 AC-04.7).
  2. **Check and promote domain skills.** List every domain skill the legacy tree supplied, for example `tellurium`, `pkpd-modeling`, `sympy`, and `uncertainty-and-units`. Confirm that each one is available in the user-level skill set. Copy any skill that exists only in the legacy tree to the user level before the legacy copy is deleted. Record the list.
  3. **Install the user bundle and `dss`.** Install the `drews-science-skills` bundle at user level, using an adapter from the bundle's `adapters/` folder. Install the `dss` CLI and confirm that `dss --help` runs non-interactively. The `project` adapter target MUST NOT be used, because it creates `.agents/` links inside the repository.
  4. **One commit.** In a single commit: run `git rm -r .agents`; remove `.agents/` lines from `.git/info/exclude`; replace `AGENTS.md` with the lean project file from `templates/project-AGENTS.md`; add `model_doc.yaml`, `_quarto.yml`, `index.qmd`, `.gitignore`, `docs/decisions/`, and `scenarios/` (including `scenarios/provenance/`); and remove from the index any tracked `*.html`, `_output/`, or `_freeze/` path with `git rm --cached`. The commit message names the `legacy-pre-dss` tag.
  5. **Fresh-clone verification.** Clone the repository into an empty directory outside the working tree. In the clone, confirm that no `.agents/` path exists and that no `*.html` file is tracked. Then run `dss extract-narrative --model-doc model_doc.yaml --check`, `dss check-symbols`, `dss verify-freeze audit --manifest freezes/<inv_or_tag>.json` for each manifest, and the project test suite. Record each command's output. A check that was not run is reported as not run.
- **AC-08.25 Frozen files keep their paths during migration.** Step 4 MUST NOT move or edit any file named in an existing freeze manifest: scenario, preregistration, data, or provenance ledger. If the layout requires such a move, record a new freeze under the new paths (Standard 04 AC-04.5, option b) and leave the legacy manifest unchanged as history.
- **AC-08.26 Private data during migration.** If step 4 finds individual-level data in `data/raw/` or elsewhere in tracked files, move it to `data/private/` and untrack it (Standard 04 AC-04.24). Removing data from the tree does not remove it from history. Any history rewrite is the scientist's decision (Standard 04 AC-04.26).
- **AC-08.27 Fix forward.** If step 5 fails, correct the problem in a new commit. Do not reset, rebase, or force-push the migration. To undo it, use `git revert`.

## 5. Non-Goals & Anti-Patterns

**Non-goals**

- Requiring a single programming language. Python, R, and polyglot repositories are all valid.
- Mandating a renderer other than Quarto, or a container or Nix environment (Standard 04 §5).
- Automating the migration with a script. The protocol is manual, and each step is reviewed.
- Moving bundle rules into a project to make it self-contained. A project is complete when its facts are in the repository and its rules are referenced from the user bundle.

**Anti-patterns**

- A `.agents/` directory in a science repository, or an `.git/info/exclude` entry that hides one.
- An `AGENTS.md` that points into `.agents/` or contains a local absolute path.
- Copies of bundle skills, rules, or decision records inside a project.
- Agent-authored reviews or run reports stored in `references/`.
- `output-dir: _output` in `_quarto.yml`, which moves rendered pages away from their sources.
- Tracked `*.html`, `_output/`, or `_freeze/` (Standard 05 AC-05.23).
- Moving a scenario, preregistration, or data file that a freeze manifest records, without a new freeze.
- Editing a legacy freeze manifest to point at new paths so that it passes the audit.
- Installing the bundle with the `project` adapter target during migration.
- Versioned runner copies such as `run_confirmatory_v2.py` under `src/<pkg>/workflows/` or `scripts/`.
- Resetting, rebasing, or force-pushing a migration commit to make a failed verification disappear.
