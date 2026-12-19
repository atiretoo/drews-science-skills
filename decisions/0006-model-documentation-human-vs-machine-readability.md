# ADR-0006: Model documentation, human vs. machine readability

## Metadata

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** 1 Scientist + Agents

## Context and Problem Statement

Phase 1 found two documentation needs that pull against each other. The first is human readability and conceptual replication: a reader must be able to rebuild the model from the document alone, with its purpose, entities, processes, and assumptions stated in plain language. The second is machine-verifiable metadata: symbols, parameters, units, and provenance must be checkable against `src/` and the scenario YAML (ADR-0005).

The Phase 1 evidence on both sides:

- **Prose drifted from code.** Hand-typed numbers in prose and tables diverged from the tables and from code. Examples include `cholesterol` `21b457e` (Jensen γ values, an `HFC` classification, and symbol names) and `hpt-axis` inv3 (`P_mass_0` 0.068 in the plan, 0.094 in the prereg). The `hpt-axis` manuscript stated 21 equations where `src/` integrated 23 states (`research/03` §1).
- **Diagrams needed a structure.** Single-page diagrams were unreadable. Multi-page `flowchart LR` atlases, with a system overview and one page per compartment, worked (`cholesterol` `notebooks/07-integrated-triad-diagrams*.qmd`, and the equivalents in `hpt-axis` and `t2d-ir`). Nested `direction TB` subgraphs inside `flowchart LR` caused vertical stacking and tiny fonts.
- **Machine-checkable symbol registries worked when generated.** `model_symbols.csv` rendered programmatically in Quarto (102 rows in `hpt-axis`, 144 in `t2d-ir`) stayed in step only where a coverage check existed. `cholesterol` still ships a header-only file.

The models span two classes, and the choice must hold for both:

- **Continuous-time ODE systems**, such as the `cholesterol`, `hpt-axis`, and `t2d-ir` models: state equations, equilibria or 24-hour periodic orbits, Jacobians, and forcing.
- **Discrete-time stochastic population and population-genetics models**, such as Wright-Fisher, Leslie, and individual-based models: transition probabilities, demographic and environmental stochasticity, inheritance and selection rules, and replicate counts. ODD was designed for individual-based and stochastic models and is the most established narrative standard for them.

`research/03-human-vs-machine-model-documentation.md` compared the options. Its residual finding was that a Tier 2 YAML registry plus a Quarto Atlas still leaves the narrative as hand-written prose, which can drift from the functions that implement the model. Option C+ closes that gap.

## Decision Drivers

- Conceptual replication: a competent reader can rebuild the model from the document.
- Machine verifiability: symbols, parameters, units, and provenance are checked against `src/` and the scenario YAML.
- Narrative must not drift from the code that defines the model's boundary.
- Single source of truth: no hand-typed numbers in prose (ADR-0005).
- Maintenance cost for 1 Scientist + Agents must stay low, so the approach cannot require a documentation team.
- Coverage of both continuous ODE and discrete-time stochastic models with one approach.
- Context of Use and caveats must be stated explicitly, and must appear in the documentation itself (warning-placard practice from NASA-STD-7009B and COU from Erdemir et al., 2020).
- Quarto rendering, which the repos already use.

## Considered Options

- **A. Full ODD prose.** Each model is documented in a hand-written Markdown narrative following the seven ODD elements: Purpose; Entities, state variables, and scales; Process overview and scheduling; Design concepts; Initialization; Input; Submodels.
- **B. TRACE Model Card + YAML + Atlas.** A structured model card with TRACE-style credibility and provenance fields, written as YAML and rendered. Mermaid atlases carry the structure. No narrative beyond the card.
- **C. Tiered hybrid: ODD-structured YAML rendered to Quarto + Atlas.** A YAML document per model whose fields follow the ODD elements, plus a TRACE-style card. Quarto renders the YAML into tables, atlas pages, and prose. The narrative for model mechanics is still written by hand in Quarto.
- **C+. Tiered hybrid, plus boundary-function narrative extraction.** Option C, with one change: the mechanistic narrative for the model's boundary functions is extracted at render time from the source. Python docstrings are read with the AST module, and R roxygen2 blocks are read from the `#'` comments. Only three roles are extracted: `driver`, `ode_rhs`, and `step_kernel`. Helper and utility functions are excluded.

### Assessment by Model Class

Source: `research/03-human-vs-machine-model-documentation.md` §3. This is a desk assessment of the options against the three repos and a worked discrete-time stochastic sketch (§4). It is not an empirical test on the three repos.

| Criterion | A. Full ODD prose | B. TRACE card + YAML/Atlas | C. Tiered hybrid | C+. Tiered hybrid + boundary extraction |
| :--- | :--- | :--- | :--- | :--- |
| Conceptual replication, continuous ODE | Good, but equations must be pasted and can drift | Weak narrative; reader reconstructs logic from equations | Good, equations rendered from one source | Good; `ode_rhs` narrative is pulled from the RHS function |
| Conceptual replication, discrete stochastic | Strong (ODD's home ground) | Weak on process scheduling and design concepts | Strong at Tier 2 | Strong; `step_kernel` narrative covers update order and RNG draws |
| Machine verification of symbols and parameters | None unless added separately | Strong | Strong (shared with ADR-0005) | Strong (same registry plus submodel `code_ref` checks) |
| Drift risk for mechanistic prose | High | Low for numbers; medium for prose | Medium (hand-written mechanics) | Low (boundary prose is extracted from code at build) |
| Maintenance cost for 1 Scientist + Agents | High | Low | Medium (requires a renderer and schema) | Medium (renderer, schema, and docstring discipline) |
| Readability of raw source file | High | Medium | Medium (nested YAML can be dense) | Medium–High (docstrings are read in place) |

## Decision Outcome

Chosen option: "C+. Tiered hybrid ODD-YAML with Quarto Atlas and boundary-function narrative extraction", because it is the only option that meets both sides of the tension from one source. The mechanistic narrative for stochastic and ODE models is extracted from the functions that define the model's boundary, so the prose cannot drift from the code without the build failing. The YAML/CSV registry gives machine checks on symbols and parameters, and the Tier 1 card gives human triage.

The tiers are:

| Tier | Cadence | Artifact | Required content |
| :--- | :--- | :--- | :--- |
| **Tier 1** | Every release | One-page TRACE Model Card | Context of Use, Warning Placard, V&V status |
| **Tier 2** | Every minor release | `model_doc.yaml` registry, Quarto Atlas, extracted boundary narratives | States, inputs, parameters, and submodels with `code_ref`; `flowchart LR` atlas and programmatic tables; narratives extracted from `driver`, `ode_rhs`, and `step_kernel` functions |
| **Tier 3** | Optional (complex IBMs, journal supplements) | Full ODD supplement | Assembled from the same YAML and extracted narratives; no separately hand-written copy |

Boundary-function extraction (C+) applies only to three roles:

- `driver`: a function that produces an external input or forcing schedule.
- `ode_rhs`: the right-hand side of a continuous-time system.
- `step_kernel`: the one-step-ahead transition of a discrete-time model, including draw order and absorbing states.

Helper and utility functions (for example overflow-safe Hill helpers, root finders, I/O, and unit conversion) are never extracted. Their behavior is verified by tests under Standard 02, not by narrative.

### Acceptance basis

The earlier draft of this ADR made acceptance conditional on `research/03` testing the assessment against real models from the three repos and a discrete-time stochastic model. `research/03` is a desk review with a worked sketch. It is not that empirical test. This ADR is accepted on the desk review, the Phase 1 evidence, and the worked sketch. The empirical test remains open. It is recorded as a follow-up under Consequences. If the test contradicts the assessment, a superseding ADR is required.

Until the Phase 4 documentation verifier and renderer exist, Tier 2 and Tier 3 are normative for new minor releases. Existing releases convert when next released, as ADR-0005 does for scenarios.

### Consequences

- Positive: Humans get a readable narrative for the mechanics of stochastic and ODE models. Machines get checkable symbols, parameters, and provenance.
- Positive: Boundary-function prose is pulled from source at build time, which removes the code-to-doc drift that the Phase 1 projects showed for hand-written mechanics.
- Positive: Prose numbers and diagrams are rendered from the same source, which removes the drift seen in Phase 1.
- Positive: Helper exclusion keeps the narrative short and avoids documenting implementation details that change often.
- Negative: A YAML schema, an AST and roxygen2 extractor, and a renderer must be built and kept working. This is real maintenance for one scientist.
- Negative: Overly deep YAML hurts readability. Tier 2 fields must be kept shallow.
- Negative: Extraction checks presence, role, and consistency. It does not check that a docstring is true. Semantic correctness stays with the red-team review (Standard 01 AC-01.14).
- Negative: A change inside a helper can change boundary behavior without changing the boundary docstring. Mitigation: boundary docstrings must state any helper-level guard or clamp that affects results (Standard 02 AC-02.2), and the clamp count is reported.
- Negative: The empirical test of the assessment on the three repos and on a discrete-time stochastic model is not yet done. Mitigation: it is an explicit follow-up, and any contradiction triggers a superseding ADR.
- Negative (expected for A): High drift risk and no machine check.
- Negative (expected for B): Weak conceptual replication for stochastic models, which is where replication is hardest.

## Evidence and Links

- `research/01-project-lessons-synthesis.md` §2.E (versioned Mermaid atlases; `model_symbols.csv`; Quarto HTML rule; prose numbers and red-team reviews).
- `research/01-project-lessons-synthesis.md` §2.A (single source of truth for plan, prereg, and manuscript).
- `research/02-external-standards-and-gap-analysis.md` §2 (TRACE and ODD: adopt the TRACE checklist and an explicit human-readable narrative; reject bureaucracy; NASA-STD-7009B warning placards; Erdemir et al., 2020, COU).
- `research/03-human-vs-machine-model-documentation.md`: the option comparison (§2–§4), the recommendation (§5), and the boundary-function addendum (§6).
- `standards/05-model-documentation-atlases-and-symbols.md`: normative requirements for the tiers, the extraction rules, symbol coverage, atlases, and archiving.
- `standards/06-cross-model-interfaces.md` and `standards/07-academic-writing-and-manuscripts.md`: consumers of the same registry and number rules.
- `cholesterol` `21b457e`; `hpt-axis` inv3 commits `e1d0de7`, `883422e`, `d327047`; `hpt-axis` `src/` overflow-safe Hill helpers in `d56ddaa`.
- Related: ADR-0002 (`standards/05` and `templates/` layering), ADR-0005 (YAML schema and symbol registry).
