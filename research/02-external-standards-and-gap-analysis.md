# External Standards, Ecosystem Audit & Gap Analysis

**Date:** 2026-12-18  
**Purpose:** Map existing Antigravity built-in science plugins and `K-Dense-AI` skills against a broadened **Quantitative Mechanistic & Simulation Modeling + Academic Scientific Writing** lifecycle (spanning continuous-time ODEs, discrete-time stochastic population & population-genetics models, and PK/PD/physiological systems), evaluate external credibility/documentation standards, and propose a vendor-agnostic (`agents.md` / `agentskills.io`) architecture and prioritized backlog for `drews-science-skills`.

**Operating Model:** **1 Scientist + Agents.** A second human reviewer is welcome when available, never a required gate. Rigor comes from automated verification checks, adversarial agent red-team passes, and targeted human domain-assumption checkpoints.

---

## 1. Ecosystem Overlap & Gap Matrix

We evaluated three existing sources—**Antigravity built-in science plugins** (70 skills across `chemistry`, `genomics`, `scientific-literature`, `structural-biology`, `science-overview`), **`K-Dense-AI/scientific-agent-skills`** (~170+ empirical/domain skills), and **`K-Dense-AI/science-superpowers`** (15 methodology skills)—against an **8-stage modeling & scientific writing lifecycle**.

| Lifecycle Stage | Existing Coverage (Built-ins & K-Dense) | Critical Gaps for Mechanistic & Stochastic Modeling | Disposition |
| :--- | :--- | :--- | :--- |
| **1. Question Framing & Context of Use (COU)** | `framing-research-questions`, `surveying-prior-work` (`science-superpowers`) | Built for empirical dataset hypothesis testing ("don't peek at data"). No distinction between **Exploratory Model Construction** vs. **Confirmatory Simulation**, no **Context of Use (COU)** / model-risk tiering, and no **Calibration vs. Validation split** rule. | **Adapt / Extend** |
| **2. Literature & Parameter Provenance** | Built-ins: `pubmed_database`, `literature_search_{openalex,europepmc,arxiv,biorxiv}`, `paper_finder`, `paper_processing`, `citation_checker`, `dataset_curator`. | Strong search/extraction, but no **parameter provenance ledger** (value, units, source DOI/PMID, errata vs. published paper, distribution/CV, calibrated vs. fixed) or **YAML-scenario + SHA-256-hashed CSV** provenance convention. | **Use Built-ins As-Is** (literature) + **Build Net-New** (YAML provenance & errata audit) |
| **3. Conceptual Model, Formulation & Interfaces** | `tellurium` (SBML/Antimony), `pkpd-modeling`, `sympy` (`K-Dense`) | Covers ODE/SBML basics, but no standard for **discrete-time stochastic population & population-genetics** formulations (transition probabilities, demographic/environmental stochasticity, inheritance/selection rules), **cross-model coupling contracts** ($f_k(1)=1$, commit-SHA pinning), **QSSA justification**, or **boundary/domain guards**. | **Keep Domain Skills Available** + **Build Net-New** (formulation hygiene & interface contracts) |
| **4. Code Verification, Provenance & Unit Integrity** | `uncertainty-and-units` (`K-Dense`), `verifying-results-before-claiming` (`science-superpowers`) | Missing mechanistic & stochastic verification checks: mass/probability-simplex conservation, deterministic-limit & analytical special-case checks (e.g., Hardy-Weinberg, Wright-Fisher, Leslie $\lambda$), RNG seed/stream reproducibility, MC replicate sizing, solver tolerance sweeps (`rtol`/`atol`), R↔Python parity canaries, and freezing **code + YAML scenarios + seeds + SHA-256 CSVs** (not just `.md` + raw data). | **Adapt / Extend** (with Python freeze verifier) |
| **5. Dynamical Systems, Sensitivity & UQ Analysis** | *None* in Antigravity built-ins or `science-superpowers` (`sympy` is general algebra). | **Largest gap.** Needs a **model-agnostic tiered sensitivity hierarchy**: (0) Analytic/IFT where tractable; (1) Default **MC sampling across parameter distributions + interaction-capable metamodel** with assumption/linearity diagnostics; (2) **Sobol' variance-based fallback** when metamodel assumptions/linearity fail; (3) **Morris Elementary Effects screening** upfront for compute-intensive models (`> 10 min` per `1,000` replicates). Also missing ODE Jacobian/Floquet/singularity/multistart checks and stochastic variance/extinction/fixation metrics. | **Build Net-New** (core differentiator of this repo) |
| **6. Validation Benchmarks & Red-Team Review** | `preregistering-analysis`, `investigating-anomalous-results`, `requesting-red-team-review`, `statistical-reviewer` (`science-superpowers`) | `statistical-reviewer` focuses on p-values/empirical bias. Missing **1-scientist + agents adversarial red-team** checks: calibration-as-validation leakage, Stage-1 vs. Stage-2 remediation labeling, post-freeze `src/` drift, and prose-vs-table number verification. | **Adapt / Extend** |
| **7. Versioned Model Documentation & Atlases** | `quarto-authoring`, `bio-reporting-quarto-reports`, `reporting-and-archiving-findings` | No standard for balancing **human readability & conceptual replication** (e.g., ODD narrative) with **machine-verifiable metadata** (YAML/CSV + Mermaid atlases + TRACE Model Cards), symbol coverage checks, or Quarto HTML/cache gitignore hygiene. | **Use Quarto Skills As-Is** + **Research Project (`research/03`) + Build Net-New** |
| **8. Academic Manuscript Writing & Archiving** | Built-ins: `citation_checker`, `citation_check_viewer`; `K-Dense` reporting skills; external `luwill/research-skills` & `drarunmitra/research-skills`. | `hpt-axis` manuscript lessons showed missing guardrails for: programmatic prose numbers from result tables, defining every state/parameter around equations, audience-calibrated notation, consistent section/appendix (`A–F`) cross-refs, honest calibration-vs-validation framing, and DOI/PMID citation verification. | **Use `citation_checker` As-Is** + **Build Net-New** (manuscript authoring & QA) |

*(Note: Other open-source skill repos surveyed—`luwill/research-skills` and `drarunmitra/research-skills`—are useful inspiration for Stage 8 academic writing and peer-review workflows, while `learningmatter-mit/AtomisticSkills`, `neverbiasu/awesome-research-skills`, and `Orchestra-Research/AI-Research-SKILLs` focus on atomistic MD/MLIPs or ML experiments; none cover mechanistic ODE or stochastic population/pop-gen modeling.)*

---

## 2. External Standards & Inspiration Synthesis

Rather than inventing governance from scratch, we distill high-leverage practices from established modeling and software-engineering standards—while explicitly rejecting multi-committee/enterprise bureaucracy that slows a **1-scientist + agents** workflow.

| Standard / Framework | Core Contribution | What to Adopt | What Bureaucracy to Reject / Open Question |
| :--- | :--- | :--- | :--- |
| **Erdemir et al. (2020)** *Ten Simple Rules for Credible M&S in Healthcare* | 10 concise rules centered on Context of Use, appropriate data, explicit limitations, independent review, and competing implementations. | **Adopt:** Explicit **Context of Use (COU)**, competing-implementation parity checks, explicit limitation/domain-of-validity tables, adversarial (red-team) review. | Nothing—already lightweight. |
| **TRACE** (Grimm et al., 2014) & **ODD** (Grimm et al., 2020) | Structured "modeling notebook" (TRACE) + 7-element narrative protocol (ODD: Overview, Design concepts, Details) designed for human conceptual replication, especially in ecological/stochastic/IBM models. | **Adopt:** Core TRACE credibility checklist + explicit human-readable conceptual narrative alongside machine-verifiable metadata. | **Open Research Project (`research/03`):** Explicitly compare **ODD narrative** vs. **TRACE Model Card** vs. **Hybrid ODD-YAML** (structured YAML generating human-readable Quarto prose/tables) for human readability and replication across ODE and stochastic models. |
| **ASME V&V 40** / **FDA MIDD (ICH M15, PBPK, QSP)** | Separates **Verification** (solving equations right) from **Validation** (solving the right equations for COU); scales rigor to decision risk. | **Adopt:** Strict Verification vs. Validation separation; tiered rigor (Exploratory vs. Confirmatory/Decision); mandatory calibration-vs-validation dataset split. | **Reject:** Formal FDA eCTD submission templates and multi-human/committee sign-off gates (**1 Scientist + Agents** baseline; 2nd human optional, never gating). |
| **NASA-STD-7009B** | Configuration management, data pedigree, and **warning placards** / caveats for model limitations. | **Adopt:** Explicit **Model Caveats / Warning Placard** block in atlases, model cards, and reports (valid domain, unverified parameters, normalization sensitivity). | **Reject:** Aerospace QA paperwork and formal board reviews. |
| **COMBINE / PEtab / SBML / SED-ML / FAIR4RS** | Vendor-neutral separation of model structure, simulation experiment, and calibration data/bounds (PEtab uses YAML + TSV). | **Adopt:** **YAML-first scenario & metadata manifests** (one YAML per modeling scenario referencing large input/output CSVs with SHA-256 provenance hashes); architectural separation of `src/` vs. scenarios vs. metadata. | **Reject:** Mandating XML/SBML/SED-ML serialization for every R/Python script when `src/` + YAML + hashed CSVs is sufficient (support SBML import/export on demand). |
| **Good Enough Practices** (Wilson et al., 2017) | Pragmatic project layout, immutable `data/raw/`, DRY parameterized scripts, automated table/figure generation. | **Adopt:** Immutable `data/raw/`, zero hand-typed numbers in prose, parameterized runner scripts (stop copy-forking `02_run_confirmatory_suite_v*.py`). | Nothing—aligns 100% with Phase 1 lessons. |
| **MADR** (Markdown Architectural Decision Records) | Short, immutable, git-tracked records (`Context → Drivers → Options → Outcome → Consequences`). | **Adopt:** `decisions/NNNN-<slug>.md` using MADR Minimal/Standard format for settled methodology and architecture choices. | **Reject:** Heavy enterprise architecture review boards. |

---

## 3. Agent-Agnostic Repository Architecture Proposal

Following `https://agents.md` and `https://agentskills.io`, the repository keeps a **100% vendor-neutral Markdown/YAML/Python/Quarto core** at the root and isolates tool-specific wiring inside `adapters/`:

```text
drews-science-skills/
├── AGENTS.md                   # Open root router (<150 lines, agents.md spec): points to standards/, decisions/, skills/, templates/
├── README.md                   # Human overview + installation guide across Antigravity, OpenCode, Claude Code, Cursor
├── standards/                  # Normative outcomes, rationale, and acceptance criteria ("why & what")
│   ├── 01-modeling-lifecycle.md
│   ├── 02-verification-sensitivity-and-dynamical-analysis.md
│   ├── 03-parameter-provenance-and-calibration.md
│   ├── 04-reproducibility-and-versioning.md
│   ├── 05-model-documentation-atlases-and-symbols.md
│   ├── 06-cross-model-interfaces.md
│   └── 07-academic-writing-and-manuscripts.md
├── decisions/                  # MADR Decision Log (immutable rationale for settled choices)
│   ├── 0000-template.md
│   └── 0001-...md
├── skills/                     # Open Agent Skills format (agentskills.io): <skill-name>/SKILL.md + scripts/references/
│   └── <skill-name>/SKILL.md
├── templates/                  # Tool-agnostic instantiable artifacts (project-AGENTS.md, scenario-config.yaml, etc.)
├── research/                   # Phase 1-2 synthesis + Phase 3 ODD-vs-Model-Card research (`research/03-...`)
└── adapters/                   # Optional, thin vendor-specific wrappers (zero duplication of core content)
    ├── antigravity/            # Optional plugin.json + rules/skills symlink/install helper -> ~/.gemini/config/
    ├── claude-code/            # Symlink/install helper for CLAUDE.md -> AGENTS.md & .claude/skills/
    └── install.ps1 / install.sh # Registers central skills/ & AGENTS.md into a target project or global tool config
```

### Key Architectural Policies
1. **Replace Vendored Workflow, Keep Domain Skills Available:** Replace the copy-pasted `.agents/` `science-superpowers` workflow files in project repos with `drews-science-skills` workflow skills, while keeping useful domain skills (`tellurium`, `pkpd-modeling`, `sympy`, `uncertainty-and-units`, plus Antigravity built-in science plugins) available on demand via registry/adapters—removing unrelated skills (`13c-metabolic-flux`, `cobrapy`, etc.) from project repos.
2. **YAML Scenarios + SHA-256-Hashed CSVs:** Use **YAML files** for per-scenario configuration, parameter overrides, seeds, and provenance metadata; reserve **CSV files** for large tabular inputs/outputs referenced by path + SHA-256 hash inside the YAML.
3. **Projects Stay Lean:** Individual science repos (`cholesterol`, `hpt-axis`, `t2d-ir`, and future population/pop-gen repos) keep only a ~40–60 line project-specific `AGENTS.md` and mount this central repo via `adapters/`.

---

## 4. Revised Prioritized Backlog for Phases 3–4

### A. Seed Decision Log (`decisions/`)
1. `0001-agent-agnostic-repo-and-adapter-architecture.md` — Open `agents.md` + `agentskills.io` core, `adapters/` wrappers, and **1 Scientist + Agents** operating model.
2. `0002-separation-of-standards-rules-skills-templates.md` — Why normative `standards/`, thin `AGENTS.md` routing, `skills/` runbooks, and `decisions/` ADRs are distinct layers.
3. `0003-replace-workflow-keep-domain-skills.md` — Replace vendored `science-superpowers` workflow copies with modeling-adapted workflow skills; keep domain skills (`tellurium`, `pkpd-modeling`, `sympy`, `uncertainty-and-units`, built-ins) available on demand.
4. `0004-exploratory-remediation-vs-confirmatory-gates.md` — Mode 1 (Exploratory/Construction) vs. Mode 2 (Confirmatory with Python-verified **code + YAML + seed + data** freezes), Stage-1 primary verdict, and calibration-vs-validation split.
5. `0005-yaml-scenarios-hashed-csvs-and-provenance.md` — YAML per scenario & metadata/provenance manifests referencing large SHA-256-hashed CSVs; programmatic prose numbers from result tables.
6. `0006-model-documentation-human-vs-machine-readability.md` *(Status: Proposed — finalized after `research/03` compares ODD vs. Model Card vs. Hybrid ODD-YAML).*

### B. Core Standards (`standards/`)
1. **`01-modeling-lifecycle.md`**: COU definition, 1-scientist + agents workflow, Mode 1 vs. Mode 2, Stage-1 primary verdict rule, `exploratory-remediation` labeling, and calibration-vs-validation split.
2. **`02-verification-sensitivity-and-dynamical-analysis.md`**: Model-agnostic Verification vs. Validation across **ODEs and discrete-time stochastic population / pop-gen models**:
   - *Verification:* Conservation / probability-simplex checks, deterministic-limit & analytical special-case checks (Hardy-Weinberg, Wright-Fisher, Leslie $\lambda$), RNG seed/stream reproducibility, solver tolerance sweeps (`rtol`/`atol`), R↔Python parity canaries, continuous extremum finding.
   - *Dynamical & Stochastic Analysis:* ODE equilibrium linearization (fixed point vs. 24h periodic orbit/Floquet), singularity/boundary-guard checks, multistart/continuation scope language; stochastic stationary/transient distributions, extinction/fixation probabilities, and replicate-count sizing.
   - *Tiered Sensitivity & Elasticity Hierarchy:*
     - **Tier 0:** Analytic / Implicit Function Theorem (IFT) where tractable (1st/2nd-order derivatives, Jensen curvature).
     - **Tier 1 (Default general method):** Monte Carlo sampling across parameter distributions + an appropriate interaction-capable **metamodel** (e.g., polynomial/GAM/GP) to compute sensitivity and elasticity, paired with **assumption and linearity diagnostics**.
     - **Tier 2 (Fallback):** Variance-based **Sobol' indices** when metamodel assumptions or linearity checks fail.
     - **Tier 3 (Compute-intensive pre-screening, `> 10 min` for `1,000` replicates):** **Morris Elementary Effects** screening to rank parameters and focus MC/Sobol' on the influential subset.
3. **`03-parameter-provenance-and-calibration.md`**: YAML provenance schema (DOI/PMID, errata vs. paper, distribution/uncertainty, calibrated vs. fixed), pre-implementation errata audit, SHA-256 checksums for referenced CSVs, explicit units.
4. **`04-reproducibility-and-versioning.md`**: Python-verified **code SHA + YAML + seeds + hashed CSV** freezes, semantic versioning + git tags, parameterized runners (no copy-forking), `uv`/`renv` hygiene, stale worktree cleanup, private data separation.
5. **`05-model-documentation-atlases-and-symbols.md`**: YAML/CSV symbol coverage checks against `src/`, versioned multi-page `flowchart LR` Mermaid atlases (`svg`, `htmlLabels`, no nested `TB`), Quarto HTML hygiene, red-team report archiving, and human-readable model docs (informed by `research/03`).
6. **`06-cross-model-interfaces.md`**: Producer/consumer YAML/JSON contracts, units, reference invariants (e.g., $f_k(1)=1$), golden-file tests across profiles, commit-SHA pinning.
7. **`07-academic-writing-and-manuscripts.md`**: Programmatic prose numbers from result tables, defining every state/parameter around equations, audience-calibrated notation, consistent section/appendix (`A–F`) cross-refs, honest calibration-vs-validation framing, and DOI/PMID verification via `citation_checker`.

### C. Core Templates (`templates/`)
1. `project-AGENTS.md` — Lean (~40–60 line) project-level template inheriting central standards.
2. `scenario-config.yaml` — Scenario parameters, provenance metadata, RNG seed/compute budget, and SHA-256 references to large input CSVs.
3. `simulation-preregistration.md` — Model-agnostic prereg template (ODE fixed point/periodic orbit OR stochastic/discrete-time regime, code SHA + YAML + seed freeze, calibration/validation split, Prior Outcome / Deviation section).
4. `trace-model-card.md` — Initial lightweight model card (to be reconciled with `research/03` ODD findings).
5. `diagram-atlas.qmd` — Working multi-page Quarto + Mermaid `flowchart LR` + programmatic symbol-table template.
6. `interface-contract.md` — Cross-model coupling contract template.
7. `manuscript-checklist.md` — Pre-submission QA checklist distilled from `hpt-axis` manuscript lessons.

### D. Priority Skills (`skills/`)
1. **`mechanistic-prereg-and-freeze`** *(Adapt/Extend)* — Includes a cross-platform **Python verifier script** (`scripts/verify_freeze.py`) checking code commit SHA, YAML/CSV SHA-256 provenance, seeds, and symbol coverage.
2. **`model-verification-and-sensitivity-audit`** *(Net-New)* — Unified runbook for ODE dynamical checks, discrete-time stochastic population/pop-gen verification, and the Tiered Sensitivity workflow (Analytic/IFT → MC+interaction metamodel → Sobol' fallback → Morris screening).
3. **`parameter-provenance-and-errata-audit`** *(Net-New)* — YAML provenance ledger, pre-implementation paper-vs-code errata check, and CSV SHA-256 verification.
4. **`model-documentation-and-diagram-atlas`** *(Net-New)* — Symbol coverage verification + multi-page Mermaid Quarto atlas + human-readable documentation structure (informed by `research/03`).
5. **`cross-model-interface-contract`** *(Net-New)* — Coupling contract design, invariant testing, JSON manifests, commit-SHA pinning.
6. **`mechanistic-red-team-review`** *(Adapt/Extend)* — 1-scientist + agents adversarial review protocol (code drift, calibration-as-validation, prose-vs-table numbers, solver/stochastic checks) + archiving the review report in-repo.
7. **`academic-manuscript-authoring-and-qa`** *(Net-New)* — Programmatic numbers, equation/symbol definitions, appendix numbering, calibration/validation narrative integrity, and citation audit.

### E. Dedicated Mini-Research Project (`research/03-human-vs-machine-model-documentation.md`)
- Evaluate **ODD Protocol** (Grimm et al., 2020) vs. **TRACE Model Card** vs. **Hybrid ODD-YAML** (structured YAML rendered into human-readable Quarto prose/tables) specifically for **human readability, conceptual replication, and maintenance cost** across both continuous ODE and stochastic discrete-time population/pop-gen models—so ADR-0006 and Standard 05 are evidence-based rather than guessed.

---

## 5. Decisions Locked In & Quick Confirmation Before Phase 3

| Decision | Status |
| :--- | :--- |
| **Scope:** ODEs + discrete-time stochastic population & pop-gen models + academic writing | **Locked In** |
| **Operating Model:** 1 Scientist + Agents (2nd human optional, never gating) | **Locked In** |
| **Skills Strategy:** Replace vendored `science-superpowers` workflow; keep domain skills available on demand | **Locked In** |
| **Data/Config Format:** YAML per scenario + provenance metadata referencing SHA-256-hashed CSVs | **Locked In** |
| **Freeze Enforcement:** Cross-platform Python verifier checking code SHA + YAML/CSV SHA-256 + seeds | **Locked In** |
| **Repo Architecture:** Vendor-neutral `agents.md` / `agentskills.io` root + thin `adapters/` | **Locked In** |

**Two quick confirmations before starting Phase 3:**
1. **Screening Method Name:** For compute-intensive models (`> 10 min` for `1,000` replicates), **Morris Elementary Effects** is the standard screening method before MC/Sobol' (which sounds similar to "Hill" in memory, whereas Hill usually refers to Hill kinetics). Confirm we should use **Morris Elementary Effects** (with optional rank-regression/PRCC as a quick check)?
2. **Sequencing of `research/03`:** Should we run the **ODD vs. Model Card (`research/03`)** mini-study **first** (before writing `standards/05-*` and `decisions/0006-*`), or **in parallel** with scaffolding the core `AGENTS.md`, `adapters/`, and Standards 01–04?
