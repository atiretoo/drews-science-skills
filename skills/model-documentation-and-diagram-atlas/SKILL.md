---
name: model-documentation-and-diagram-atlas
description: "Implements Standard 05 for model documentation. Use to write model_doc.yaml, annotate boundary functions (driver, ode_rhs, step_kernel) with docstring or roxygen2 narratives, extract those narratives with the bundled ast and roxygen reader, build a multi-page Mermaid diagram atlas from the Quarto template, and keep atlas snapshots and symbol coverage consistent."
metadata:
  version: "0.2.0"
---

# Model Documentation and Diagram Atlas

Runbook for `standards/05-model-documentation-atlases-and-symbols.md` and `standards/08-repository-structure-and-migration.md`. Standard 05 holds the normative text. This file gives the steps and documents the `dss` CLI commands. AC numbers refer to Standard 05.

## When to use

- Setting up Tier 2 documentation for a model: `model_doc.yaml` (the authoritative symbol registry), `docs/atlases/atlas.qmd`, and extracted narratives (AC-05.2).
- Adding or changing a boundary function, or the narrative that describes it.
- Rendering or updating `docs/atlases/atlas.qmd` for a release.

## Documentation tiers

| Tier | Contents | When (AC) |
| :--- | :--- | :--- |
| 1: model card | One-page TRACE-style summary at `docs/model-card.md`: context of use, warning placard, V&V status. Every number rendered from a script output | Every release (AC-05.1). Start from `templates/trace-model-card.md` |
| 2: registry and atlas | `model_doc.yaml` (authoritative symbol registry), Quarto atlas (`docs/atlases/atlas.qmd`), extracted boundary narratives | Every minor release (AC-05.2) |
| 3: supplement | ODD-structured supplement, assembled from Tier 2 sources and never hand-copied | Optional (AC-05.3) |

## Boundary roles

Only three roles are allowed. Each boundary function has exactly one (Standard 05 §1, AC-05.4):

| Role | Meaning | The narrative must state (AC-05.10) |
| :--- | :--- | :--- |
| `driver` | Produces an external input or forcing schedule | The schedule or input, its time units, and its discrete steps |
| `ode_rhs` | Right-hand side of a continuous-time system | The equations, the coupling, and the units of each term |
| `step_kernel` | One-step transition of a discrete-time model | The order of draws, the distributions, absorbing states, and the time index of each update |

Helpers and utilities (guards, root finders, unit conversions, I/O) are never extracted (AC-05.7). The extractor rejects a `code_ref` that names one, or any role other than the three above.

## Step 1: Create `model_doc.yaml`

Copy `templates/model_doc.yaml` to the project root and replace every `<...>` placeholder. Its `submodels` list is the only place that references boundary functions:

```yaml
submodels:
  - id: "rhs_compartments"
    description: "right-hand side of the compartment ODE"
    boundary_role: "ode_rhs"                       # driver | ode_rhs | step_kernel
    code_ref: "src/<package>/rhs.py::<rhs_function>"
    extract_narrative: true
    equations: []
```

`code_ref` takes either form, and the extractor accepts both `::` and `#` as separators:

- a string: `src/<package>/rhs.py::<function>` or `src/<package>/rhs.py#<function>`;
- a mapping: `{path: "src/<package>/rhs.py", symbol: "<function>"}`.

Paths are repo-relative. Keep numeric values out of this file. Values belong in `scenarios/<scenario_id>/scenario.yaml` and `scenarios/provenance/parameters.yaml` (see the `parameter-provenance-and-errata-audit` skill).

## Step 2: Annotate each boundary function

Every boundary function MUST carry a `model_role:` line (Python) or `@modelRole` tag (R) matching `boundary_role` in `model_doc.yaml` (AC-05.6).

### Python (`ast`, no import)

Put a `model_role:` line in the docstring. If a `Model Narrative:` section is present, the extractor uses only that section. Otherwise it uses the whole docstring, with the role line removed.

```python
def rhs_compartments(t, x, u):
    """Two-compartment right-hand side.

    model_role: ode_rhs

    Model Narrative:
        dx_1/dt = u_1 - k_1 * x_1   [mg/d]
        dx_2/dt = k_1 * x_1 - k_2 * x_2   [mg/d]
        Domain: states are non-negative (model_doc.yaml states).

    Args:
        t: time [d].
    """
```

Accepted section headers, in priority order: `Model Narrative:`, `ODD Submodel:`, `Narrative:`. A section ends at the next column-0 header such as `Args:`.

### R (roxygen2 reader, no R runtime)

The extractor reads the contiguous `#'` block directly above `name <- function(...)` or `name = function(...)`.

```r
#' Two-compartment right-hand side
#'
#' @section Model Narrative:
#' dx_1/dt = u_1 - k_1 x_1 [mg/d]
#' dx_2/dt = k_1 x_1 - k_2 x_2 [mg/d]
#' @modelRole ode_rhs
rhs_compartments <- function(t, state, params) {
  # ...
}
```

Narrative selection, in order: `@section Model Narrative:`, then an `@model-narrative` tag, then the description and `@details` text. `@param`, `@return`, `@export`, and other tags are dropped.

Not verified in this change: R was not run. AC-05.6 requires `@modelRole` to be registered with the package's roxygen configuration, so roxygen2 emits no unknown-tag warning. Before relying on the tag in an R package, confirm the registration mechanism for the installed roxygen2 version.

## Step 3: Run the extractor

Use the bundled `dss extract-narrative` command (or `dss-extract-narrative` / `python -m drews_science_skills.extract_model_narrative`). It runs on Python 3.9 or later without importing or executing model code. Quote `--ref` arguments.

```text
dss extract-narrative --model-doc model_doc.yaml --check --format md
dss extract-narrative --model-doc model_doc.yaml
dss extract-narrative --ref "src/<package>/rhs.py::rhs_compartments" --role ode_rhs
```

| Option | Behavior |
| :--- | :--- |
| `--model-doc PATH` | Reads `submodels`. Extracts entries with `extract_narrative: true`. Paths resolve from the directory of `model_doc.yaml` |
| `--ref PATH#FUNC` or `PATH::FUNC` | Extracts one function. Paths resolve from the working directory. `--role` is required unless the docstring or roxygen block carries the role tag |
| `--root DIR` | Overrides the directory that `code_ref` paths resolve from |
| `--format json` | Default. A JSON list of `{id, code_ref, boundary_role, location, signature, narrative_source, narrative}` |
| `--format md` | Markdown blocks, one per function |
| `--check` | Validates every submodel, including those with `extract_narrative: false`. Prints one `PASS` or `FAIL` line per submodel, or a JSON status list with `--format json`. Exits 0 only if all pass |

Exit codes: 0 success, 1 extraction or validation failure, 2 usage error. In extraction mode, a failure writes nothing to stdout and writes every error to stderr. In `--check` mode, the status report goes to stdout and the exit code carries the result.

Rules the extractor enforces:

- `boundary_role` must be one of `driver`, `ode_rhs`, or `step_kernel`. `helper`, `utility`, and unknown roles are rejected (AC-05.4, AC-05.7).
- A declared role must match a role tag in the source, if the source carries one (AC-05.6).
- The function must exist. A duplicate definition is an error, because the reference is ambiguous.
- The narrative must be non-empty after the role tag is removed (AC-05.5).
- `code_ref` paths must be repo-relative. Absolute paths are rejected, so local paths never appear in output.
- The module is never imported or executed. Python is read with `ast.parse`.

`templates/diagram-atlas.qmd` invokes `dss-extract-narrative` (or falls back to `python -m drews_science_skills.extract_model_narrative`), so projects do not copy `extract_model_narrative.py` into `scripts/`.

Not checked by the extractor alone (run `dss check-symbols` and Standard 05 checks):

- the count of excluded functions per release (AC-05.7);
- numeric literals in narratives against registry values (AC-05.8);
- the presence of `model_role:` or `@modelRole` in every boundary docstring/roxygen block (AC-05.6);
- symbol coverage between `src/` declarations and `model_doc.yaml` (AC-05.11, AC-05.12 via `dss check-symbols`);
- registry schema and units (AC-05.13);
- atlas structure, direction, and edge-label rules (AC-05.15 to AC-05.18);
- tracked `*.html`, `_output/`, `_site/`, `/.quarto/`, or `_freeze/` (AC-05.23).

## Step 4: Symbol registry (`model_doc.yaml`)

`model_doc.yaml` is the single authoritative symbol registry (AC-05.12, AC-05.13).

- Every entry in `states`, `inputs`, and `parameters` carries non-empty `symbol`, `units` (`[-]` when dimensionless), and `description`.
- State and parameter names in `src/` (or `R/`) are declared as literals, so `dss check-symbols` can read them without running the model: a module-level tuple, list, or dict of strings in Python, or a top-level named character vector in R (AC-05.11).
- Run `dss check-symbols` to enforce 100% two-way coverage (`n_covered / n_src`).
- An optional `model_symbols.csv` (`symbol,category,units,default,description,diagram_page,kind`) can be generated via `dss export-symbols`. Do not hand-maintain a separate CSV.
- Counts of states, parameters, and equations in prose or on cards are rendered from `model_doc.yaml` or from `src/` declarations, never typed by hand (AC-05.14).

## Step 5: Build the atlas

1. Copy `templates/diagram-atlas.qmd` to `docs/atlases/atlas.qmd`, and replace the placeholders.
2. Ensure `_quarto.yml` uses `templates/project-quarto.yml` (`project: type: default`, `embed-resources: true`, no `output-dir`) so HTML renders alongside the `.qmd` source.
3. The template locates the project root through `model_doc.yaml` (working for Python, R, and polyglot repos) and calls `dss-extract-narrative` (or `python -m drews_science_skills.extract_model_narrative`).
4. The project Python environment needs `pyyaml`.
5. Render with `quarto render docs/atlases/atlas.qmd --to html`. The HTML and Quarto caches stay untracked via `templates/project-gitignore` (AC-05.22, AC-05.23).

The template reads `model_doc.yaml` and the extractor's JSON output. Its last cell checks that every state and input symbol appears on at least one Mermaid page.

Atlas rules (AC-05.15 to AC-05.19):

- One system overview page, then one page per compartment or submodel. Each page is a `flowchart LR`.
- Each diagram starts with the init directive `%%{init: {"flowchart": {"htmlLabels": true, "wrappingWidth": 600}}}%%`. Use `mermaid-format: svg` and a neutral or high-contrast theme.
- No `direction TB`, `direction TD`, or `direction BT` inside a subgraph. Nested direction stacks vertically and produces tiny fonts.
- Quote every edge label. Edge labels that carry a flux or rate include units, for example `A -->|"k_el x_1 [mg/d]"| B`.
- Node and edge labels come from `model_doc.yaml`. Hand edits are for layout only.

Snapshots (AC-05.20, AC-05.21): when a minor release ships, copy `docs/atlases/atlas.qmd` to `docs/atlases/atlas-v0.x.qmd` in the same commit as the release tag. Never edit a snapshot afterwards. List it in the freeze manifest.

## Step 6: Archive the red-team review

Each Tier 2 or Tier 3 release needs an archived red-team review in a reviews directory, for example `reviews/red-team/`. Name it with the release version and the freeze commit. Give each finding an ID and a disposition (AC-05.25, Standard 01 AC-01.14). Never store it in `references/` (Standard 03 AC-03.3).

## Anti-patterns

- Hand-written mechanism prose that repeats a boundary function. It drifts.
- Extracting a helper's docstring to fill an empty narrative.
- Accepting an empty docstring or empty `code_ref` as a pass.
- A state count typed by hand.
- `direction TB` inside a `flowchart LR` atlas.
- Unquoted edge labels, or edge labels without units.
- Overwriting an `atlas-v0.x.qmd` snapshot.
- Committing `_output/`, `_freeze/`, or rendered `*.html`.
- Numeric literals in narratives that disagree with the registry.
- Personal or clinical identifiers in model cards, atlases, or narratives (AC-05.26).

## Related files

- `standards/05-model-documentation-atlases-and-symbols.md`: normative text.
- `templates/model_doc.yaml`: starter registry.
- `templates/diagram-atlas.qmd`: starter atlas that reads `model_doc.yaml`.
- `skills/parameter-provenance-and-errata-audit/SKILL.md`: parameter values and provenance.
- `skills/cross-model-interface-contract/SKILL.md`: coupling documentation between models.
- `decisions/0006-model-documentation-human-vs-machine-readability.md`: rationale for the tiers.
