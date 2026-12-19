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
