# Human-Readable vs. Machine-Verifiable Model Documentation: ODD, TRACE Model Cards, and Hybrid ODD-YAML

**Date:** 2026-12-18  
**Purpose:** Evaluate model documentation paradigms across **continuous-time ODE/PKPD models** and **discrete-time stochastic population & population-genetics models** so `decisions/0006-model-documentation-human-vs-machine-readability.md` and `standards/05-model-documentation-atlases-and-symbols.md` are evidence-based.

---

## 1. Research Question & Context

In Phase 1–2, a core tension emerged:
- **Machine-verifiable artifacts** (`model_symbols.csv`, scenario YAML + SHA-256 CSVs, automated coverage checks, and Mermaid diagrams) prevent code↔documentation drift and make models auditable by agents and CI.
- **Human-centered narrative** (the **ODD** protocol—Overview, Design concepts, Details—and **TRACE** credibility documentation) is designed so a domain scientist, clinician, peer reviewer, or future-self can *understand the conceptual logic, scheduling, stochasticity, and biological assumptions* and independently re-implement the model without reverse-engineering raw source code.

Neither extreme works well alone under a **1 Scientist + Agents** operating model:
- Pure prose ODDs drift from `src/` (as seen in `hpt-axis`, where the manuscript stated 21 equations while `src/` integrated 23 states).
- Pure machine tables (`model_symbols.csv` + Mermaid) omit *why* a discrete-time event order, stochastic distribution, or structural assumption was chosen—especially critical for **discrete-time stochastic population & population-genetics models**, where update order (e.g., density dependence before vs. after dispersal/selection), absorbing boundaries, and RNG structure cannot be inferred from a static symbol table.

---

## 2. Evidence Review of Candidate Paradigms

### A. ODD Protocol (Grimm et al., 2010; 2020 *JASSS* Update)
- **Strengths:** Standardized 7-element structure (*Purpose & patterns; Entities, state variables & scales; Process overview & scheduling; Design concepts; Initialization; Input data; Submodels*). Empirically proven for **conceptual replication** of discrete-time, individual-based, ecological, and stochastic population models where update order and emergence matter.
- **Known Weaknesses (explicitly acknowledged in Grimm et al., 2020):**
  1. **Length vs. Readability:** Full ODDs routinely bloat to 20–40+ pages, exhausting reviewers. Grimm et al. (2020) responded by recommending a **two-tier** pattern: a concise summary in the main paper + full ODD in supplements.
  2. **Code-to-Doc Drift:** Narrative prose detached from code drifts whenever parameters, equations, or submodels change. Grimm et al. (2020) explicitly recommended linking ODD subsections directly to source-code functions/modules.
  3. **Rigidity for Equation-Driven ODEs:** Continuous-time ODE systems are often clearer as grouped differential equations + compartment diagrams than forced through ABM-centric *Design concepts* (e.g., "sensing", "learning", "collectives").

### B. TRACE & Model Cards (Grimm et al., 2014; Mitchell et al., 2019; QSP/OMF)
- **Strengths:** Compact "nutrition label" / executive summary covering **Context of Use (COU)**, intended vs. out-of-scope uses, data pedigree, verification/validation summary, and **warning placards / caveats** (NASA-STD-7009B). Ideal for rapid human triage and reviewer orientation.
- **Known Weaknesses:** Too high-level for independent human re-implementation (omits step-by-step submodel scheduling, transition equations, and edge-case rules). Also, static markdown cards still drift unless populated from structured metadata.

### C. Hybrid ODD-YAML + Programmatic Quarto Atlas
- **Pattern:** Store structured model metadata, entities/states, parameters, scales, scheduling steps, and caveats in **structured YAML** (paired with `src/` and hashed CSVs), and render human-readable **Quarto** narrative, tables, equations, and `flowchart LR` Mermaid diagrams directly from that single source of truth.
- **Strengths:** Eliminates manual table/number copy-pasting, supports automated symbol-coverage checks against `src/`, and preserves a clean, readable human narrative (with ODD's *Overview / Scheduling / Design Rationale / Submodels* structure adapted cleanly to both ODEs and stochastic discrete-time models).
- **Risk if Over-Engineered:** Trying to force *every* sentence of scientific rationale into rigid YAML keys makes authoring painful. Narrative rationale belongs in Markdown/Quarto prose; structured inventories (states, inputs, parameters, schedule order, caveats, V&V status) belong in YAML/CSV.

---

## 3. Comparative Evaluation Matrix

| Criterion | Option A: Full ODD Prose | Option B: TRACE Model Card + YAML/Atlas | Option C: Tiered Hybrid ODD-YAML + Quarto Atlas |
| :--- | :---: | :---: | :---: |
| **1. Human Conceptual Comprehension** | High (structured narrative), though long | High for quick triage; shallow on mechanics | **High** (1-page Model Card summary + structured narrative) |
| **2. Independent Human Re-Implementation** | **High** (especially discrete-time/stochastic) | Low–Medium (diagrams + tables, missing schedule/rationale) | **High** (explicit scheduling, equations, submodels, code links) |
| **3. Machine Verifiability & Drift Prevention** | Low (prose drifts from `src/`) | High for symbols/tables; prose caveats can drift | **High** (YAML/CSV symbols & schedule verified against `src/`) |
| **4. Maintenance Burden (1 Scientist + Agents)** | High if maintained by hand | Low | **Low–Medium** (agents update YAML + Quarto; CI/scripts check coverage) |
| **5. Fit for Continuous ODE / PKPD Models** | Medium (ABM-centric *Design concepts* feel forced) | High | **High** (grouped ODE blocks + Mermaid compartments + caveats) |
| **6. Fit for Discrete-Time Stochastic Pop / Pop-Gen** | **High** | Medium (misses update order & stochasticity details) | **High** (explicit step order, RNG/transition rules, boundary handling) |

---

## 4. Worked Mini-Sketch: Side-by-Side Comparison

Consider a **stochastic discrete-time Ricker population model with demographic & environmental stochasticity** (e.g., $N_{t+1} \sim \text{Poisson}(N_t \exp(r_t (1 - N_t/K)))$, $r_t \sim \mathcal{N}(\bar{r}, \sigma_e^2)$, absorbing extinction at $N_t = 0$):

- **Option A (Full ODD Prose):** Requires writing all 7 ODD sections in prose, including boilerplate for unused ABM concepts (*Adaptation*, *Objectives*, *Learning*, *Prediction*), and hand-typing parameter tables that drift when `sigma_e` or `K` changes.
- **Option B (Model Card + YAML/Atlas):** Lists `N`, `r_bar`, `sigma_e`, `K` in `model_symbols` and draws a 2-node Mermaid diagram, with a 1-page Model Card. A human reader sees *what* the parameters are and the caveats, but must open `src/` to verify whether environmental noise $r_t$ is drawn *before* or *after* density dependence, or whether $N_{t+1}$ is Poisson vs. Negative Binomial.
- **Option C (Tiered Hybrid ODD-YAML + Quarto Atlas):**
  1. **Layer 1 — 1-Page Model Card (Human Triage):** COU, model family (`discrete-time-stochastic`), key assumptions, V&V status, and **Warning Placard** (e.g., valid for $N_0 \ge 10$; no Allee effect).
  2. **Layer 2 — Structured YAML + Programmatic Quarto Atlas (Machine-Verifiable Core):** `model_doc.yaml` defines `states`, `inputs`, `parameters` (with units & provenance), `schedule_order` (`[1: draw r_t, 2: compute lambda_t, 3: sample Poisson N_{t+1}, 4: check extinction]`), and `code_refs` (`src/pop_model.py#step`). Quarto renders the parameter/state tables and Mermaid flow directly from YAML/CSV, and `verify_freeze.py` checks 100% symbol coverage against `src/`.
  3. **Layer 3 — Concise Human Submodel Narrative (In-Place `.qmd`):** Short prose explaining *why* Poisson demographic stochasticity and normal $r_t$ were chosen, plus exact equations—omitting irrelevant ABM ODD boilerplate (`N/A` items collapsed).

---

## 5. Recommendation for `decisions/0006` and `standards/05`

**Recommend Option C: Tiered Hybrid ODD-YAML + Quarto Atlas** (with ODD's *Design Concepts* adapted by model family so ODE models aren't forced through ABM-only sections):
1. **Tier 1 (Every model release):** A **1-page TRACE Model Card** (human executive summary + COU + Warning Placard + V&V summary).
2. **Tier 2 (Every minor release):** A **machine-verifiable `model_doc.yaml` / symbol registry** + **Quarto Diagram & Equation Atlas** (`flowchart LR` Mermaid + programmatic parameter/state tables + explicit **Process Overview & Scheduling** block for discrete-time/stochastic models, or **Grouped ODE Equations** for continuous-time models).
3. **Tier 3 (Optional for complex IBMs / multi-scale stochastic models or journal supplements):** Full **ODD Supplement** generated from the same YAML + narrative blocks, with explicit `src/` function pointers per Grimm et al. (2020).

## 6. Addendum: Boundary-Function Narrative Extraction (Option C+)

**Date:** 2026-12-19. **Adopted in:** `decisions/0006-model-documentation-human-vs-machine-readability.md` (Option C+). **Normative requirements:** `standards/05-model-documentation-atlases-and-symbols.md` §4.2.

### 6.1 Residual gap in Option C

Option C (§5) renders the registry, tables, and atlases from YAML, which removes hand-typed numbers. The mechanistic narrative (what the drivers do, how the equations couple, and in what order a discrete-time step draws its random variates) is still written by hand in Quarto. That text is exposed to the same drift that Phase 1 documented for numbers, now at the level of mechanism. Grimm et al. (2020), as summarized in §2.A, recommended linking ODD subsections to source-code functions for this reason. Option C did not specify how.

### 6.2 Proposal

Pull the narrative for a model's **boundary functions** from the source at render time:

- **Python:** read the function's docstring with the standard `ast` module (`ast.get_docstring` on the tagged `FunctionDef`). A tag line `model_role: <role>` in the docstring marks the function for extraction.
- **R:** read the tagged roxygen2 block (`#'`) immediately above the function. The tag `@modelRole <role>` marks it. Custom roxygen2 tags must be registered with the package's roxygen configuration. Confirm the mechanism against the installed roxygen2 version before adoption, so that the build does not emit unknown-tag warnings.

The extracted text fills the Tier 2 submodel narrative slot in the YAML. The YAML `code_ref` (path and symbol) and the source docstring together define the narrative, so a code change and its narrative change arrive in the same commit.

### 6.3 Why these three roles

Each role matches a place where the conceptual model is defined, and where update order or equation structure matters for replication:

| Role | Covers | ODD element it feeds | Why it is narrative-worthy |
| :--- | :--- | :--- | :--- |
| `driver` | An external input or forcing schedule (for example a meal, dosing, or circadian schedule) | Input data; Process overview and scheduling | The schedule is the input a reader must reproduce. Discrete steps (for example tablet strengths) belong here. |
| `ode_rhs` | The right-hand side `f(t, x, θ)` of a continuous-time system | Submodels (grouped equations) | The equations and their couplings are the mechanism. Equations alone do not show the intent. |
| `step_kernel` | The one-step-ahead transition of a discrete-time model, including the draw order and absorbing states | Process overview and scheduling; Submodels | Update order decides the outcome. In the §4 Ricker sketch, the order of the normal draw and the density term changes the model. A static symbol table cannot show it. |

### 6.4 Why helpers and utilities are excluded

Helpers (for example overflow-safe Hill helpers, root finders such as `brentq`-based event location, unit conversion, and I/O) are implementation detail. Their correct behavior is a verification property (Standard 02), not a conceptual one. Documenting them in the narrative has three costs:

1. **Noise.** The reader gets numerical mechanics that are not part of the model's concept, which buries the scheduling and equation narrative.
2. **Churn.** Helpers change for performance or stability reasons more often than the model changes, so their prose drifts or needs constant edits.
3. **False authority.** A docstring on a helper reads as a model claim. A helper's correctness is tested by unit and parity tests, not by prose.

Evidence from the mined projects: `hpt-axis` `d56ddaa` required overflow-safe Hill helpers, which Standard 02 AC-02.3 now governs. `t2d-ir` `periodic_audit.py` uses `brentq` root finding to locate events (Standard 02 AC-02.6). Both are correctness guarantees with tests, not model concepts. Standard 05 §5 forbids extracting them.

### 6.5 What extraction eliminates, and what it does not

**Eliminated:** a boundary function's narrative cannot silently disagree with its own docstring, because the docstring is the narrative. Renaming or removing a boundary function, or changing its role tag, fails the build if the YAML `code_ref` no longer resolves. An empty docstring fails the build (Standard 05 AC-05.5).

**Not eliminated:**

- A docstring can be wrong. Extraction checks presence, role, and resolution. Truth is checked by the red-team review (Standard 01 AC-01.14).
- A helper change can alter boundary behavior without touching the boundary docstring. Mitigation: boundary docstrings must state any helper-level guard or clamp that changes results. Clamps are logged and counted (Standard 02 AC-02.2 and AC-02.3).
- Numbers inside docstrings can drift from the registry. Mitigation: numeric literals in extracted narratives must match a registry value and its units, or be marked as dimensionless structural constants (Standard 05 AC-05.8).

### 6.6 Revised comparison

| Criterion | Option C (§5) | Option C+ (this addendum) |
| :--- | :--- | :--- |
| Mechanism narrative drift | Medium (hand-written) | Low for boundary functions (extracted at build); not applicable to helpers, which are excluded by design |
| Independent re-implementation of stochastic models | High at Tier 2 | High; `step_kernel` narrative is pulled from the function that fixes the update order |
| Maintenance | Medium | Medium; adds docstring tagging discipline and an extractor |
| Readability of source | Medium | Medium–High; docstrings are read in place, and helpers are not documented in prose |

### 6.7 Status

Specified in `standards/05` §4.2. Implementation (the extractor, the verifier, and the renderer) is pending the Phase 4 `model-documentation-and-diagram-atlas` skill. The empirical test of Option C+ against real models from the three repos and a discrete-time stochastic model is pending too (`decisions/0006` Consequences). The acceptance of ADR-0006 rests on the desk review in §§2–5 and this addendum, and it does not claim that empirical test.
