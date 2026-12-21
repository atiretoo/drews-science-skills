---
name: science-repo-scaffold-and-migrate
description: "Implements Standard 08 to scaffold a new Python, R, or polyglot science repository or migrate a legacy repository with .agents/ workflow copies onto the canonical layout using the Atomic 5-Step Legacy Migration Protocol and dss CLI."
metadata:
  version: "0.2.0"
---

# Science Repository Scaffolding and Legacy Migration

Runbook for `standards/08-repository-structure-and-migration.md`. The standard holds the normative text. AC numbers refer to Standard 08.

## When to use

- Creating a new science repository (Python, R, or polyglot; single-study or multi-investigation).
- Migrating a legacy repository that vendors `.agents/` workflow copies, `scripts/verify_freeze.py`, or scattered provenance/preregistration paths onto the Standard 08 layout.

## Workflow A: Scaffold a new science repository

1. **Instantiate root files from `templates/`:**
   - `AGENTS.md` from `templates/project-AGENTS.md` (keep 40–60 lines of project facts; name `drews-science-skills`, never `.agents/` or local home-directory paths; AC-08.2).
   - `.gitignore` from `templates/project-gitignore` (AC-08.5).
   - `_quarto.yml` from `templates/project-quarto.yml` (`project: type: default` with `embed-resources: true` and no `output-dir`; AC-08.4).
   - `index.qmd` from `templates/project-index.qmd` (AC-08.4).
   - `model_doc.yaml` from `templates/model_doc.yaml` (single authoritative symbol registry; Standard 05 AC-05.12).
   - `README.md` summarizing the project and referencing the user-level `drews-science-skills` bundle.

2. **Add language manifests and source directories (AC-08.3, AC-08.9, AC-08.15):**
   - **Python:** `pyproject.toml` with `requires-python = ">=3.12"` and a `[project.scripts]` CLI entry point pointing to `src/<pkg>/cli.py`; `uv.lock`; confirmatory runner in `src/<pkg>/workflows/`.
   - **R:** `DESCRIPTION`, `R/` for package/model code, `scripts/` for the confirmatory R runner, and `renv.lock` only if a freeze executes R (Standard 04 AC-04.15).
   - **Polyglot:** Python files above plus `DESCRIPTION`, R code in `src/r/` (never both `R/` and `src/r/`), and R runner in `scripts/`.

3. **Create the canonical directories (Standard 08 §4.1):**
   - `scenarios/provenance/` (`errata-audit.md`, `parameters.yaml`, `datasets.yaml`, `checksums.sha256`).
   - `scenarios/<scenario_id>/scenario.yaml` (one folder per scenario, from `templates/scenario-config.yaml`).
   - `freezes/` (manifests written by `dss verify-freeze manifest` as `freezes/<inv_or_tag>.json`).
   - `data/raw/` (immutable), `data/derived/`, `data/private/` (gitignored).
   - `docs/model-card.md` (from `templates/trace-model-card.md`), `docs/decisions/` (copy `decisions/0000-template.md` only—never bundle ADRs), `docs/atlases/` (`atlas.qmd` from `templates/diagram-atlas.qmd`), `docs/investigations/<inv_id>/`, `docs/interfaces/`, `docs/manuscript/`.
   - `references/pdfs/` and `references/markdown/` (external literature only; AC-08.12, AC-08.23).
   - `results/` and `reviews/red-team/` and `tests/`.

4. **Verify the scaffold:**
   - Run `dss extract-narrative --model-doc model_doc.yaml --check` and `dss check-symbols`.
   - Run `quarto render index.qmd --to html` and confirm `git status --short` shows no tracked `.html` file.
   - Run the project test suite (`uv run pytest` or R tests).

## Workflow B: Atomic 5-Step Legacy Migration Protocol (AC-08.24 to AC-08.27)

Execute steps 1–5 in strict order and record each step's output before starting the next.

1. **Tag the legacy state:**
   ```powershell
   git tag -a legacy-pre-dss HEAD -m "Legacy repository state before Standard 08 / dss migration"
   ```
   Never move or delete `legacy-pre-dss` (Standard 04 AC-04.7).

2. **Check and promote domain skills:**
   - Inventory every domain skill inside the legacy `.agents/` tree (e.g., `tellurium`, `pkpd-modeling`, `sympy`, `uncertainty-and-units`).
   - Confirm each exists in the user-level skill set; copy any project-only domain skill to the user level before deleting `.agents/`. Record the list.

3. **Install the user bundle and `dss` CLI:**
   - Install `drews-science-skills` at user level using `adapters/install.ps1` or `adapters/install.sh` (e.g., `-Target antigravity`, `claude-code`, or `opencode`).
   - **NEVER** run `-Target project` / `--target project` during or after migration (AC-08.19, AC-08.24).
   - Install `dss` (`pip` / `uv tool`) and verify `dss --help` runs non-interactively.

4. **Execute ONE atomic migration commit:**
   - Remove vendored governance: `git rm -r .agents`.
   - Remove any `.agents/` lines from `.git/info/exclude` (AC-08.21).
   - Replace `AGENTS.md` from `templates/project-AGENTS.md` (40–60 lines, zero `.agents/` or absolute paths).
   - Add/align `model_doc.yaml`, `_quarto.yml` (`templates/project-quarto.yml`), `index.qmd` (`templates/project-index.qmd`), `.gitignore` (`templates/project-gitignore`), `docs/decisions/0000-template.md`, and `scenarios/provenance/`.
   - Untrack any previously committed `*.html`, `_output/`, `_site/`, `/.quarto/`, or `_freeze/` artifacts via `git rm --cached`.
   - If individual-level data exists under tracked files, move it to `data/private/` and untrack it (AC-08.26; history rewrites are the scientist's decision).
   - **Preserve frozen paths (AC-08.25):** Do NOT move or edit any file referenced by an existing freeze manifest in `freezes/`. If a layout move is needed, leave the legacy manifest untouched as history and cut a new freeze under the new paths.
   - Commit everything in **one commit** whose message names `legacy-pre-dss`.

5. **Verify on a fresh clone (AC-08.24 step 5):**
   - Clone the repository into a fresh temporary directory outside the working tree (`git clone <repo> <tmp-clone>`).
   - Confirm zero `.agents/` paths and zero tracked `*.html` files (`git ls-files "*.html" ".agents*"`).
   - Run and record:
     - `dss extract-narrative --model-doc model_doc.yaml --check`
     - `dss check-symbols`
     - `dss verify-freeze audit --manifest freezes/<inv_or_tag>.json` (for every freeze manifest)
     - Project test suite (`uv run pytest` and/or R checks)
   - If any check fails, **fix forward** in a new commit (AC-08.27). Never reset, rebase, or force-push the migration commit.

## Anti-patterns

- Keeping `.agents/` in `.git/info/exclude` or using `-Target project` after migration.
- Reference paths pointing into `.agents/` or local home directories inside `AGENTS.md` or docs.
- Storing red-team reviews or run critiques in `references/`.
- Setting `output-dir: _output` in `_quarto.yml`.
- Moving or editing files pinned in an existing freeze manifest without cutting a new freeze.
