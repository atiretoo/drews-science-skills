# AGENTS.md: `<project-name>`

Inherits the router in `drews-science-skills` (`AGENTS.md`, `standards/`, `decisions/`, `skills/`). Read that file first. This file declares only project facts.

## Project

- Project: `<project-name>` (repository: `<repo-name>`)
- Model family: `<continuous-ode | discrete-time-stochastic | hybrid>` (details in `model_doc.yaml`)
- Version: `<X.Y.Z>`, single source is `[project] version` in `pyproject.toml` (Standard 04 AC-04.10)
- Current mode: `1 (exploratory)` until a freeze tag exists. Latest freeze: `none`

## Context of Use

- Question: `<one sentence>`
- Decision or inference supported: `<decision or inference>`
- Quantities of interest [units]: `<QoI_1 [unit]>`, `<QoI_2 [unit]>`
- Population or regime: `<population, parameter box, or dose range, with units>`
- Acceptable error per QoI: `<value [unit]>`
- Risk tier: `<1 | 2 | 3>` (Standard 01 §3.1). Use tier 3 for dosing, clinical interpretation, or forcing schedules.
- COU record: `docs/investigations/<inv_id>/preregistration.md`

## Units and Equilibrium Type

- Time: `<d | min>`. Amount: `<mg | mol | count>`. Concentration: `<unit>`.
- Every parameter, output column, and threshold carries units. Dimensionless quantities are written `[-]`.
- Equilibrium or regime type: `<fixed_point | periodic_orbit(T = <value> [<unit>]) | stochastic_stationary | stochastic_transient | none (transient only)>`. Declare it before any analysis (Standard 02 AC-02.7).

## Verification Commands

Run from the repository root. All commands are non-interactive.

- Environment: `uv sync --locked` (or `renv::restore()` for R freezes)
- Verification suite (Standard 02 AC-02.14): `uv run pytest` (or `Rscript <r-runner>`)
- Narrative & symbol checks (Standard 05): `dss extract-narrative --model-doc model_doc.yaml --check` and `dss check-symbols`
- Freeze check, Mode 2 only (Standard 04 AC-04.2): `dss verify-freeze audit --manifest freezes/<inv_or_tag>.json`
- Confirmatory run, Mode 2 only: `uv run <pkg-cli> --scenario scenarios/<scenario_id>/scenario.yaml` (or `Rscript <r-runner> --scenario ...`)
- Render browser or page: `quarto render index.qmd --to html` (HTML stays untracked)

Record the output of each command. A check that was not run is reported as not run.

## Local Boundaries

- `data/raw/` is immutable. Individual-level data lives in `data/private/` (gitignored).
- Provenance lives in `scenarios/provenance/`. Agent reviews belong in `reviews/red-team/`, never `references/`.
- Do not edit `src/` under a frozen tag. A change is a new version with a new freeze and verdict (Standard 04 AC-04.4).
- Sibling repositories are declared in `pyproject.toml` as git sources pinned to a commit SHA. Do not use `sys.path` or relative imports.
- Tracked files contain no `.agents/` paths, no personal names, no local home-directory paths, and no dated individual records.
- Generated `*.html`, `*_files/`, `/_output/`, `/.quarto/`, and `_freeze/` are never committed.
- Stop and ask the scientist before adopting an unverified parameter, a unit conversion, a dosing schedule, or an extrapolation beyond fitted bounds.
- Domain skills (`tellurium`, `pkpd-modeling`, `sympy`, `uncertainty-and-units`) load on demand from the user-level skill set.

## Project-Specific Rules

- `<one rule per line, specific to this project>`
