# ADR-0006: Model documentation, human vs. machine readability

## Metadata

- **Status:** Proposed
- **Date:** 2026-12-18
- **Deciders:** 1 Scientist + Agents

> **Acceptance pending.** This ADR is Proposed, not Accepted. Final acceptance awaits `research/03-human-vs-machine-model-documentation.md`, which is not yet written. Until this ADR is Accepted, no standard may state a documentation format as mandatory. The interim practice is the existing practice in each repo.

## Context and Problem Statement

Phase 1 found two documentation needs that pull against each other. The first is human readability and conceptual replication: a reader must be able to rebuild the model from the document alone, with its purpose, entities, processes, and assumptions stated in plain language. The second is machine-verifiable metadata: symbols, parameters, units, and provenance must be checkable against `src/` and the scenario YAML (ADR-0005).

The Phase 1 evidence on both sides:

- **Prose drifted from code.** Hand-typed numbers in prose and tables diverged from the tables and from code. Examples include `cholesterol` `21b457e` (Jensen γ values, an `HFC` classification, and symbol names) and `hpt-axis` inv3 (`P_mass_0` 0.068 in the plan, 0.094 in the prereg).
- **Diagrams needed a structure.** Single-page diagrams were unreadable. Multi-page `flowchart LR` atlases, with a system overview and one page per compartment, worked (`cholesterol` `notebooks/07-integrated-triad-diagrams*.qmd`, and the equivalents in `hpt-axis` and `t2d-ir`). Nested `direction TB` subgraphs inside `flowchart LR` caused vertical stacking and tiny fonts.
- **Machine-checkable symbol registries worked when generated.** `model_symbols.csv` rendered programmatically in Quarto (102 rows in `hpt-axis`, 144 in `t2d-ir`) stayed in step only where a coverage check existed.

The models span two classes, and the choice must hold for both:

- **Continuous-time ODE systems**, such as the `cholesterol`, `hpt-axis`, and `t2d-ir` models: state equations, equilibria or 24-hour periodic orbits, Jacobians, and forcing.
- **Discrete-time stochastic population and population-genetics models**, such as Wright-Fisher, Leslie, and individual-based models: transition probabilities, demographic and environmental stochasticity, inheritance and selection rules, and replicate counts. ODD was designed for individual-based and stochastic models and is the most established narrative standard for them.

## Decision Drivers

- Conceptual replication: a competent reader can rebuild the model from the document.
- Machine verifiability: symbols, parameters, units, and provenance are checked against `src/` and the scenario YAML.
- Single source of truth: no hand-typed numbers in prose (ADR-0005).
- Maintenance cost for 1 Scientist + Agents must stay low, so the approach cannot require a documentation team.
- Coverage of both continuous ODE and discrete-time stochastic models with one approach.
- Context of Use and caveats must be stated explicitly, and must appear in the documentation itself (warning-placard practice from NASA-STD-7009B and COU from Erdemir et al., 2020).
- Quarto rendering, which the repos already use.

## Considered Options

- **A. Full ODD prose.** Each model is documented in a hand-written Markdown narrative following the seven ODD elements: Purpose; Entities, state variables, and scales; Process overview and scheduling; Design concepts; Initialization; Input; Submodels.
- **B. TRACE Model Card + YAML + Atlas.** A structured model card with TRACE-style credibility and provenance fields, written as YAML and rendered. Mermaid atlases carry the structure. No full narrative.
- **C. Tiered hybrid: ODD-structured YAML rendered to Quarto + Atlas.** Each model has a YAML document whose fields follow the seven ODD elements, plus a minimal TRACE-style card for every model. Quarto renders the YAML into narrative prose, tables, and atlas pages. Tier 1 (all models) carries the card and symbol table. Tier 2 (stochastic or agent-based models, and any model with a process schedule) carries the full ODD fields.

### Anticipated Assessment by Model Class

These are expectations to be tested in `research/03`, not findings.

| Criterion | A. Full ODD prose | B. TRACE card + YAML/Atlas | C. Tiered hybrid |
| :--- | :--- | :--- | :--- |
| Conceptual replication, continuous ODE | Good, but equations must be pasted and can drift | Weak narrative; reader reconstructs logic from equations | Good, equations and logic rendered from one source |
| Conceptual replication, discrete stochastic | Strong (ODD's home ground) | Weak on process scheduling and design concepts | Strong at Tier 2 |
| Machine verification of symbols and parameters | None unless added separately | Strong | Strong (shared with ADR-0005) |
| Drift risk for prose numbers | High | Low | Low (rendered at build) |
| Maintenance cost for 1 Scientist + Agents | High | Low | Medium (requires a renderer and schema) |
| Readability of raw source file | High | Medium | Medium (nested YAML can be dense) |

## Decision Outcome

Chosen option (provisional): "C. Tiered hybrid", because it is the only option expected to meet both sides of the tension, human replication for stochastic models and machine verification for all models, from one source. It is provisional. The option is not Accepted until `research/03-human-vs-machine-model-documentation.md` tests the anticipated assessment above against real models from the three repos and a discrete-time stochastic model.

Until acceptance:

- No project is required to adopt any option.
- `templates/trace-model-card.md` and `templates/diagram-atlas.qmd` may be used as working drafts.
- `standards/05-model-documentation-atlases-and-symbols.md` must not state a documentation format as mandatory.

### Anticipated Consequences

- Positive (expected for C): Humans get readable narrative for stochastic and ODE models, and machines get checkable symbols, parameters, and provenance.
- Positive (expected for C): Prose numbers and diagrams are rendered from the same source, which removes the drift seen in Phase 1.
- Negative (expected for C): A YAML schema and renderer must be built and kept working, which is real maintenance for one scientist.
- Negative (expected for C): Overly deep YAML hurts readability. Tier 2 fields must be kept shallow.
- Negative (expected for A): High drift risk and no machine check.
- Negative (expected for B): Weak conceptual replication for stochastic models, which is where replication is hardest.

## Evidence and Links

- `research/01-project-lessons-synthesis.md` §2.E (Versioned Mermaid atlases; `model_symbols.csv`; Quarto HTML rule; prose numbers and red-team reviews).
- `research/01-project-lessons-synthesis.md` §2.A (single source of truth for plan, prereg, and manuscript).
- `research/02-external-standards-and-gap-analysis.md` §2 (TRACE and ODD: adopt the TRACE checklist and an explicit human-readable narrative; reject bureaucracy; NASA-STD-7009B warning placards; Erdemir et al., 2020, COU).
- `research/02-external-standards-and-gap-analysis.md` §4.E (research/03 scope: ODD vs. TRACE Model Card vs. Hybrid ODD-YAML, across continuous ODE and stochastic discrete-time models).
- `research/03-human-vs-machine-model-documentation.md`: **pending**. Required before this ADR can be Accepted.
- `cholesterol` `21b457e`; `hpt-axis` inv3 commits `e1d0de7`, `883422e`, `d327047`.
- Related: ADR-0002 (`standards/05` and `templates/` layering), ADR-0005 (YAML schema and symbol registry).
