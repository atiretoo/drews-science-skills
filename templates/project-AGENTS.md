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
- COU record: `<path to COU record>`

## Units and Equilibrium Type

- Time: `<d | min>`. Amount: `<mg | mol | count>`. Concentration: `<unit>`.
- Every parameter, output column, and threshold carries units. Dimensionless quantities are written `[-]`.
- Equilibrium or regime type: `<fixed_point | periodic_orbit(T = <value> [<unit>]) | stochastic_stationary | stochastic_transient | none (transient only)>`. Declare it before any analysis (Standard 02 AC-02.7).

## Verification Commands

Run from the repository root. All commands are non-interactive.

- Environment: `uv sync --locked`
- Verification suite (Standard 02 AC-02.14): `uv run python scripts/<verify_suite>.py`
- Freeze check, Mode 2 only (Standard 04 AC-04.2): `uv run python scripts/<verify_freeze>.py`
- Render one page: `quarto render <file>.qmd --to html` (output stays untracked)

Record the output of each command. A check that was not run is reported as not run.

## Local Boundaries

- `data/raw/` is immutable. Individual-level data lives in `data/private/` (gitignored).
- Do not edit `src/` under a frozen tag. A change is a new version with a new freeze and verdict (Standard 04 AC-04.4).
- Sibling repositories are declared in `pyproject.toml` as git sources pinned to a commit SHA. Do not use `sys.path` or relative imports.
- Tracked files contain no personal names, local home-directory paths, or dated individual records.
- Generated HTML and `_freeze/` are never committed.
- Stop and ask the scientist before adopting an unverified parameter, a unit conversion, a dosing schedule, or an extrapolation beyond fitted bounds.
- Domain skills (`tellurium`, `pkpd-modeling`, `sympy`, `uncertainty-and-units`) load on demand from the user-level skill set.

## Project-Specific Rules

- `<one rule per line, specific to this project>`
