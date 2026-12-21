---
id: standard-05
title: Model Documentation, Atlases & Symbol Coverage
status: draft
version: 0.2.0
applies_to: [ode-models, discrete-time-stochastic-models, population-genetics-models, pkpd-physiological-models, model-documentation, diagram-atlases]
related_adrs: [ADR-0002, ADR-0005, ADR-0006]
---

# Standard 05: Model Documentation, Atlases & Symbol Coverage

## 1. Purpose & Scope

This standard defines how a model is documented for a human reader and checked for drift against its code. It sets three documentation tiers (ADR-0006, Option C+), the rules for extracting narrative from model-boundary functions, the symbol coverage check against `src/`, the structure of Mermaid atlases, versioned snapshots, Quarto rendering hygiene, and archiving of red-team reports.

**In scope:** model documentation, `model_doc.yaml`, the symbol registry, Quarto atlases, model cards, and any supplement generated from them.

**Out of scope (defined elsewhere):** manuscript prose and numbers (Standard 07), cross-model interface contracts (Standard 06), verification checks and sensitivity (Standard 02), parameter provenance (Standard 03), freeze mechanics and private-data handling (Standard 04).

Normative keywords follow RFC 2119: **MUST**, **SHOULD**, **MAY**.

**Definitions**

- **Tier 1 model card:** a one-page TRACE-style summary of Context of Use (COU), Warning Placard, and V&V status.
- **Tier 2 registry and atlas:** `model_doc.yaml` (the authoritative symbol registry and model structure: states, inputs, parameters, submodels, schedule), a Quarto atlas under `docs/atlases/`, and narratives extracted from boundary functions.
- **Tier 3 supplement:** an ODD-structured supplement assembled from the Tier 2 sources. It is optional.
- **Boundary function:** a function that defines the model's conceptual boundary. It has exactly one of three roles:
  - `driver`: produces an external input or forcing schedule;
  - `ode_rhs`: the right-hand side of a continuous-time system;
  - `step_kernel`: the one-step-ahead transition of a discrete-time model, including draw order and absorbing states.
- **Helper or utility function:** any other function, including numerical guards, root finders, unit conversions, and I/O. Helpers are never extracted into narrative.
- **Symbol registry:** `model_doc.yaml` (`states`, `inputs`, and `parameters` sections; ADR-0005, ADR-0006). An optional CSV view (`model_symbols.csv`) MAY be generated with `dss export-symbols`, and MUST NOT be hand-maintained separately.
- **Atlas snapshot:** a frozen copy of an atlas, named `docs/atlases/<name>-v0.x.qmd`.

## 2. Desired Outcomes

- **O1.** Every release has the documentation tier it needs: a model card every release, a registry and atlas every minor release, and a supplement when a journal or complex IBM requires one.
- **O2.** Boundary-function narrative cannot drift from the code that defines the model, because it is extracted from that code at build time.
- **O3.** Every state and parameter declared in `src/` is documented in the registry, and the registry has no orphan rows.
- **O4.** Atlases are readable at page size, and their structure is checked.
- **O5.** Earlier atlases are kept as snapshots, not overwritten.
- **O6.** Generated HTML and Quarto caches never enter git.

## 3. Rationale & Project Evidence

### 3.1 Prose drifted from the code

- `hpt-axis` `manuscript/manuscript.qmd` stated 21 equations while `src/` integrated 23 states (`research/03` §1). The Phase 1 projects found the same class of drift in plan, prereg, and manuscript (`research/01` §2.A).
- `cholesterol` `21b457e` replaced hand-typed Jensen γ values and corrected an `HFC` state classification and symbol names that had drifted from the code.

### 3.2 The symbol registry worked only when generated and checked

- `hpt-axis` `src/config/model_symbols.csv` has 102 rows, and `t2d-ir` has 144. Both were rendered programmatically in Quarto. Both drifted when `src/` changed without a coverage check (`research/01` §2.E).
- `cholesterol` `src/config/model_symbols.csv` is a 55-byte header-only file. Its rule originated in commit `40a4f49`, but the file was never populated (`research/01` §1).
- Keeping a hand-maintained CSV beside `model_doc.yaml` created two sources of truth. Making `model_doc.yaml` the single authoritative symbol registry, checked by `dss check-symbols` with `model_symbols.csv` generated on demand by `dss export-symbols`, removes that drift.

### 3.3 Diagrams need structure

- Single-page diagrams were unreadable. Multi-page atlases with one overview and one page per compartment worked, for example `cholesterol` `notebooks/07-integrated-triad-diagrams*.qmd`.
- Mermaid v11.12 settings that worked in practice: `mermaid-format: svg` (not `js`), `htmlLabels: true`, `wrappingWidth: 600`, a neutral or high-contrast theme, and quoted edge labels.
- Nested `direction TB` subgraphs inside `flowchart LR` stacked vertically and produced tiny fonts.
- Historical snapshots (`*-v0.x.qmd`) were kept rather than overwritten.

### 3.4 Why only boundary functions are extracted

Grimm et al. (2020), as summarized in `research/03` §2.A, recommended linking ODD subsections to source code. Linking to every function would document implementation detail that changes often. The boundary functions are the places where the conceptual model lives: the schedule, the equations, and the update order (`research/03` §6.3). Helpers are correctness properties, verified by tests under Standard 02, so their prose would be noise and drift (`research/03` §6.4).

### 3.5 Quarto HTML hygiene

- `render-markdown-reviews.md` (`quarto render <file> --to html`, with `*.html` and `/_output/` ignored) kept git diffs clean. The three repos had zero tracked `.html` files (`research/01` §2.E).
- `_freeze/` was inconsistently ignored across repos. Standard 04 AC-04.28 and Standard 08 AC-08.4 now require the same ignore rules everywhere and self-contained HTML rendered alongside each source (no `output-dir: _output`).

### 3.6 Red-team reports must be archived

`cholesterol` red-team findings F-01 to F-08 were not archived, so their dispositions cannot be audited (`research/01` §2.E; Standard 01 §3.2).

## 4. Verification & Acceptance Criteria

### 4.1 Tiers

- **AC-05.1 Tier 1 every release.** Each model release MUST include a model card (`docs/model-card.md`) of one rendered page with: COU (Standard 01 §4.1 fields); a Warning Placard listing the valid domain, unverified or assumed parameters (Standard 03 AC-03.10), and known normalization sensitivities (Standard 06 AC-06.19 and AC-06.20); and V&V status with the Standard 02 check results. Every number on the card MUST be rendered from a script output (Standard 07 AC-07.1).
- **AC-05.2 Tier 2 every minor release.** Each minor release MUST include `model_doc.yaml` (the symbol registry), a Quarto atlas under `docs/atlases/`, and extracted boundary narratives (§4.2 to §4.4).
- **AC-05.3 Tier 3 optional.** A Tier 3 supplement MAY be produced for complex individual-based models or for journal supplements (under `docs/manuscript/` or `docs/investigations/<inv_id>/`). If produced, it MUST be assembled from the Tier 2 YAML and the extracted narratives. It MUST NOT contain a separately hand-written copy of extracted text.

### 4.2 `model_doc.yaml` and boundary-function narrative extraction

Each model has one `model_doc.yaml` at the repository root (`templates/model_doc.yaml`). Its `submodels` list is the only place where boundary functions are referenced.

```yaml
model_id: "example-ode-model"            # illustrative placeholder
version: "0.1.0"                         # must equal [project] version in pyproject.toml
model_family: "continuous-ode"           # continuous-ode | discrete-time-stochastic | hybrid
equilibrium_regime:
  type: "fixed_point"                    # fixed_point | periodic_orbit | stochastic_stationary | stochastic_transient | none_transient_only
  period: null
  forcing: null
states:
  - symbol: "x_1"
    description: "illustrative state"
    units: "mg"
    domain: {min: 0.0, max: null}
    src_ref: "src/example_model/rhs.py:STATE_INDEX_0"
inputs:
  - symbol: "u_1"
    description: "illustrative input"
    units: "mg/d"
    kind: "forcing"
    driver_submodel: "sm-forcing"
parameters:
  - symbol: "k_el"
    description: "illustrative parameter"
    units: "d^-1"
    provenance_ref: "scenarios/provenance/parameters.yaml#k_el"
schedule_order: []
submodels:
  - id: "sm-forcing"                     # illustrative placeholder
    description: "illustrative input schedule"
    boundary_role: "driver"              # driver | ode_rhs | step_kernel
    code_ref: "src/example_model/inputs.py::meal_schedule"   # repo-relative path::func or path#func
    extract_narrative: true
    equations: []
```

- **AC-05.4 Closed role set.** A `submodels` entry MUST have `boundary_role` equal to `driver`, `ode_rhs`, or `step_kernel`. Any other value MUST fail the extractor (`dss extract-narrative`) or verifier.
- **AC-05.5 Non-empty code reference and narrative.** Every submodel MUST have a non-empty `code_ref` (`"path::func"` or `"path#func"`, repo-relative) that resolves to a function in `src/` (or `R/`). When `extract_narrative` is `true`, the extracted narrative MUST be non-empty after the tag line is removed. The extractor MUST fail if either the reference or the narrative is empty.
- **AC-05.6 Extraction rules.**
  - **Python:** the extractor MUST read the function's docstring with `ast.get_docstring`. Every boundary function docstring MUST contain a line `model_role: <role>` whose role matches the YAML `boundary_role`.
  - **R:** the extractor MUST read the roxygen2 block (`#'`) immediately above the function. Every boundary function roxygen block MUST contain `@modelRole <role>` whose role matches the YAML `boundary_role`. The tag MUST be registered with the package's roxygen configuration, so that roxygen2 emits no unknown-tag warning. The registration mechanism MUST be confirmed against the installed roxygen2 version.
- **AC-05.7 Helper and utility exclusion.** The extractor MUST NOT extract docstrings from any function whose role tag is not one of the three roles. A `code_ref` MUST NOT point to a helper or utility. The verifier MUST report the number of excluded functions in each release record, so that exclusions stay visible.
- **AC-05.8 Numbers in narrative.** A numeric literal in an extracted narrative MUST either match a registry value with the same units, or be declared a dimensionless structural constant in the registry (`kind: structural`). The verifier MUST report each mismatch.
- **AC-05.9 Boundary behavior guards.** A boundary docstring MUST state any guard, clamp, or domain restriction that changes results at the boundary (Standard 02 AC-02.2 and AC-02.3). Helper-level guards that alter results MUST be named in the boundary docstring that uses them.
- **AC-05.10 Role content.** Narratives MUST describe the content each role requires:
  - `driver`: the schedule or input, its time units, and its discrete steps (for example, product strengths);
  - `ode_rhs`: the equations, the coupling, and the units of each term;
  - `step_kernel`: the order of draws, the distributions, absorbing states, and the time index of each update.

### 4.3 Symbol coverage against `src/`

- **AC-05.11 Readable declarations.** Each model MUST declare its state and parameter names in `src/` (or `R/`) as a literal that the verifier can read without executing the model. In Python this is a module-level tuple, list, or dict of string literals. In R this is a top-level named character vector.
- **AC-05.12 100% coverage.** `model_doc.yaml` is the single authoritative symbol registry. Every declared state, input, and parameter in `src/` MUST appear in `model_doc.yaml`. Every registry entry MUST map to a `src/` declaration, unless it has `kind: derived` or `kind: structural`. Coverage MUST be checked with `dss check-symbols`, reported as `n_covered / n_src`, and MUST be 100%. Any mismatch fails the verifier. An optional `model_symbols.csv` MAY be generated via `dss export-symbols` and MUST NOT be hand-maintained separately.
- **AC-05.13 Registry schema.** Every symbol entry in `model_doc.yaml` (`states`, `inputs`, `parameters`) MUST carry non-empty `symbol`, `units` (`[-]` when dimensionless; AGENTS.md hard guardrail 7), and `description`. When `dss export-symbols` generates `model_symbols.csv`, it MUST emit the columns `symbol,category,units,default,description,diagram_page,kind`.
- **AC-05.14 Counts from the registry.** Any count of states, parameters, or equations in prose, atlases, or cards MUST be rendered from `model_doc.yaml` or from `src/` declarations (Standard 07 AC-07.9).

### 4.4 Atlases

- **AC-05.15 Multi-page structure.** An atlas (`docs/atlases/atlas.qmd`) MUST contain one system overview page and one page per compartment or submodel. Each page MUST be a `flowchart LR`.
- **AC-05.16 Mermaid configuration.** Atlases MUST use `mermaid-format: svg` in the Quarto format, a neutral or high-contrast theme, and this Mermaid init directive at the top of each diagram:

  ```text
  %%{init: {"flowchart": {"htmlLabels": true, "wrappingWidth": 600}}}%%
  ```

- **AC-05.17 No nested direction.** A `subgraph` MUST NOT declare a `direction` other than `LR`. Any `direction TB`, `direction TD`, or `direction BT` inside a `flowchart LR` MUST fail the verifier.
- **AC-05.18 Quoted edge labels.** Every edge label MUST be quoted, for example `A -->|"k_el [1/d]"| B`. Edge labels that carry a flux or rate MUST include units.
- **AC-05.19 Generated content.** Node labels, edge labels, and programmatic tables MUST be generated from `model_doc.yaml`. Hand edits are allowed only for layout.

### 4.5 Versioning and snapshots

- **AC-05.20 Snapshot retention.** The current atlas is `docs/atlases/atlas.qmd`. When a minor release ships, the atlas MUST be copied to `docs/atlases/atlas-v0.x.qmd` in the same commit as the release tag, and the snapshot MUST NOT be edited afterward.
- **AC-05.21 Snapshots under freeze.** A snapshot MUST be listed in the freeze manifest when the release it documents is frozen (Standard 04 AC-04.1).

### 4.6 Quarto rendering hygiene

- **AC-05.22 Render command.** Documents MUST be rendered with `quarto render <file> --to html`. `_quarto.yml` MUST configure `project: type: default` with `format: html: embed-resources: true` and MUST NOT set `output-dir` (Standard 08 AC-08.4), so each self-contained `.html` renders alongside its `.qmd` or `.md` source. Only sources are committed.
- **AC-05.23 Ignored outputs.** Every project's `.gitignore` MUST ignore `*.html`, `*_files/`, `/_output/`, `/_site/`, `/.quarto/`, and `_freeze/` using `templates/project-gitignore` (Standard 04 AC-04.28). The verifier MUST fail on any tracked `*.html` file, or any tracked file under `_output/`, `_site/`, `/.quarto/`, or `_freeze/`.
- **AC-05.24 Tests on sources.** Verification and coverage checks MUST run on sources and not on rendered HTML.

### 4.7 Red-team archiving and privacy

- **AC-05.25 Archived reviews.** Each Tier 2 or Tier 3 release MUST have an archived red-team review in a reviews directory (for example `reviews/red-team/`), named with the release version and freeze commit. Each finding MUST have an ID and a disposition (Standard 01 AC-01.14). Reviews MUST NOT be stored in `references/` (Standard 03 AC-03.3).
- **AC-05.26 No personal content.** Model cards, atlases, and extracted narratives MUST NOT contain individual-level values, identifiers, or dated clinical events (Standard 04 AC-04.25).

## 5. Non-Goals & Anti-Patterns

**Non-goals**

- Full ODD prose for every model. Tier 1 and Tier 2 are the default. ODD sections that do not apply to a model family (for example ABM-only design concepts for ODE models) are not written.
- Extracting helper or utility functions into narrative, even for convenience.
- Replacing the rationale in Markdown or Quarto prose with YAML keys. Rationale stays in prose. YAML holds inventories, schedule order, caveats, and V&V status.
- Tracking rendered HTML.
- Mandating a particular diagram tool beyond Mermaid in Quarto.

**Anti-patterns**

- Hand-written mechanism prose that duplicates a boundary function (it drifts).
- Extracting a helper's docstring to fill an empty section.
- An empty docstring or empty `code_ref` passing the build.
- A state count typed by hand (`hpt-axis` 21 vs. 23).
- `direction TB` inside a `flowchart LR` atlas.
- Unquoted edge labels or edge labels without units.
- Overwriting `atlas-v0.x.qmd` snapshots.
- Committing `_output/`, `_freeze/`, or rendered `*.html`.
- Storing a red-team report in `references/`, or leaving it unarchived (`cholesterol` F-01 to F-08).
- Extracted numeric literals that disagree with the registry.
