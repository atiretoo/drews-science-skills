# Project Lessons Synthesis: `cholesterol`, `hpt-axis`, and `t2d-ir`

**Date:** 2026-12-18  
**Scope:** Synthesis of repository archaeology (203 git commits, `.agents/` trees, `docs/`, `notebooks/`, `reports/`, `references/markdown/`, `scripts/`), cross-repo diffs, and 41 locally mined Antigravity conversation transcripts across `cholesterol`, `hpt-axis`, and `t2d-ir`.

---

## 1. Executive Summary & Chronological Arc

Across three interconnected physiological modeling projects—**`cholesterol`** (79 commits, started 2026-11-10), **`hpt-axis`** (59 commits, started 2026-11-15), and **`t2d-ir`** (65 commits, started 2026-11-15)—a clear, bottom-up engineering and scientific methodology emerged organically:

1. **`cholesterol` (The Crucible):** Started with K-Dense's `science-superpowers` and `scientific-agent-skills` vendored into `.agents/`. Through hands-on friction, it evolved Quarto HTML rendering rules (`render-markdown-reviews.md`), multi-page `flowchart LR` Mermaid diagram atlases (`notebooks/07-integrated-triad-diagrams*.qmd`), mandatory equilibrium/singularity/multistability/1st- & 2nd-order Jensen sensitivity checks (`AGENTS.md`), and the `model-release-checklist.md` rule.
2. **`hpt-axis` (Clinical Translation & Manuscript Rigor):** Inherited the `.agents/` scaffold from `cholesterol`. Added formal cross-model interface contracts (`docs/interfaces/hpt_to_cholesterol_v050.md`), programmatic `src/config/model_symbols.csv` rendering (102 rows), errata-checking published models against executable code, and full manuscript + appendix authoring (`manuscript/manuscript.qmd`).
3. **`t2d-ir` (Fast-Timescale Forced Oscillations & Rapid Remediation):** Inherited the same `.agents/` scaffold, adapted `AGENTS.md` for 24-hour periodic-orbit stability (meals + circadian dawn), and ran nine versioned preregistration cycles (`v0.1.0` → `v0.4.2`) plus bidirectional coupling experiments with `hpt-axis`.

### The Cost of Copy-Paste Governance

A deterministic SHA-256 diff across `.agents/` and `AGENTS.md` in all three repositories confirms why a central repository is needed:

- **Total unique tracked paths under `.agents/` + `AGENTS.md`:** `157`
- **Byte-for-byte identical across all 3 repos:** **`156 / 157`** (every single rule and all 27 skills were copied verbatim and frozen in time across all three repos).
- **Diverged:** Only `AGENTS.md` (`cholesterol`: 2,189 B; `hpt-axis`: 2,564 B; `t2d-ir`: 2,751 B).
- **Irrelevant skill bloat:** Every repo carries unrelated domain skills (`13c-metabolic-flux`, `cobrapy`, `clinical-trial-simulation`) copied during initial setup.
- **Unimplemented rules propagated verbatim:** `model-release-checklist.md` requires `src/config/model_symbols.csv` as a single source of truth; in `cholesterol` (where the rule originated in commit `40a4f49`), `model_symbols.csv` is still a 55-byte header-only file, while `hpt-axis` (102 rows) and `t2d-ir` (144 rows) actually implemented it.

---

## 2. Evidence-Backed Lessons Taxonomy

### A. Methodology & Epistemic Gates (Where Empirical `science-superpowers` Helped vs. Clashed)

| Pattern / Finding | Evidence | Lesson for Central Standards |
| :--- | :--- | :--- |
| **Pre-data framing & freeze-first chronology worked when followed** | `hpt-axis` inv1–inv3 (`973205d`→`b2594e5`, `7d359c1`→`e270b5b`, `9cd5ab5`→`60d7df4`) and all 9 `t2d-ir` versions maintained strict `freeze → stamp → results` commit order and reported real falsifications honestly (`hpt-axis` inv1 H0 retained; inv2 crit2/5 FAIL; inv3 crit2 FAIL). | Keep the Question → Plan → Preregistration → Freeze → Execution discipline as the backbone, but adapt its mechanics for simulation. |
| **Empirical "don't peek at data" gate doesn't fit mechanistic model construction** | In `cholesterol` (session `a6121f9a`), `hpt-axis`, and `t2d-ir`, building an ODE system requires numerical exploration, parameter-unit reconciliation, and solver tuning *before* any confirmatory run. Meanwhile, `hpt-axis` `case01` (personal TSH/FT4 series, commits `7c2fb35`, `7562f75`, `a5d2923`) bypassed `docs/science-superpowers/` entirely. | Explicitly separate **Mode 1: Exploratory / Model Construction** (logged scope, unit/reproduction tests) from **Mode 2: Confirmatory Simulation** (frozen code + data + criteria). |
| **Remediation cycles labeled "Confirmatory" (Forking-Paths Risk)** | In `t2d-ir`, 9 preregistered versions yielded 3 passes (`v0.1.1`, `v0.3.1`, `v0.4.2`)—all remediations evaluated on the same `Group B` data that drove the failure diagnosis. In `cholesterol`, Stage-1 (`923ba43`) scored 2/4; `64c8d28` redefined `crit1` and extended horizon to `6,500 d`, and Stage-2 (`4797b36`) became the headline `4/4 PASS`. | Distinguish **`exploratory-remediation`** (re-testing on diagnosis-driving benchmarks) from **`confirmatory-fresh-data`** (held-out benchmarks). Designate Stage-1 as primary unless a fresh held-out set is used; record any post-failure metric/protocol change in a mandatory **Prior Outcome & Deviation** section. |
| **Calibration presented as validation** | `hpt-axis` `manuscript/manuscript.qmd` (L135, L295) sequentially calibrated 3 seasonal amplitudes (`0.03 / 0.08 / 0.01`) against athyreotic seasonal cohort data, then reported the same cohort comparison as validation (`94.5–100%` TIR). | Require an explicit **Calibration vs. Validation Split**: any parameter tuned against a dataset is *calibrated* (in-sample), never *validated* against that same dataset. |
| **`prereg.sh` freezes the document, not the code or configs** | `hpt-axis` `prereg.sh` checks only the prereg `.md`, listed raw-data hashes, and `results/` chronology. `src/` was edited *after* freezes in `hpt-axis` inv2 (`d56ddaa`), inv3 (`e1d0de7`, `883422e`, `d327047`), and `cholesterol` v0.4.2 (`592b495`). In `cholesterol`, `592b495` silently flipped `stability_confirmatory_summary.csv` and `lpa_confirmatory_summary.csv` from `TRUE` to `FALSE` without updating docs. | Freeze the **code commit/tag SHA, solver/config manifest, and random seeds** alongside the preregistration. Block merges or require re-verdict if `src/` changes under frozen confirmatory outputs. |
| **Plan ↔ Prereg ↔ Code parameter/criteria drift** | `hpt-axis` inv3 had `P_mass_0 = 0.068` in question/plan vs. `0.094` in prereg/report, while `run_investigation3.py` solved for `x0`; Suite K planned 32 rows (`n_mc=50`) but ran 16 (`n_mc=30`). `t2d-ir` `v0.3.0` plan vs. prereg disagreed on `crit4` and `G_glp_th` (`90/8` vs `92/10` vs `95/10`). `cholesterol` `v0.4.1` prereg said `P=28` while code (`9e2bf9a`) already had `P=30`. | Generate criteria tables, symbol counts, and parameter tables from **one programmatic source of truth** rather than hand-copying between plan, prereg, and manuscript. |

---

### B. Mathematical, Numerical & Dynamical Rigor

- **Mandatory Dynamical Audit (`AGENTS.md` evolution):** Prompted directly by user instructions in `cholesterol` (session `a6121f9a`, msgs 46–47), all three repos adopted mandatory equilibrium linearization (Jacobian eigenvalues), singularity/multistability search, and 1st/2nd-order partial derivatives (elasticity $\varepsilon$ and curvature $\gamma$ for Jensen's inequality).
  - *Gap observed:* In `t2d-ir`, Stage-2 preregistrations (`v0.4.x`) dropped the mandatory 1st/2nd-order sensitivity and 24h AUC/dawn-slope checks from the criteria even though `AGENTS.md` mandated them.
- **Boundary Singularities & Clamps:**
  - `cholesterol` Stage-1 conditioning audit caught the `LCAT_null` `(0, 0)` rational singularity in $\varphi_{\text{TG}}$ (`cond(J) = 2.25e15` vs. $\le 2.20\times 10^7$ interior), and earlier `v0.1`/`v0.2` anomaly investigation caught a `max(HDL_CE, 1e-9)` clamp creating a `-3.67e-10 mg/d` mass sink (fixed to `0.0`). However, the `v0.4.2` `+1.0 mg` denominator regularization (`592b495`) broke `v0.3.1` parity at `LPA=0` (`3.38e-12` → `6.70e-2`).
  - `hpt-axis` (`d56ddaa`) required overflow-safe Hill helpers and positive cubic-polynomial domain guards; user also flagged polynomial extrapolation risks outside fitted bounds (session `39a1d17b`, msg 50).
- **Equilibrium Object Type Must Be Explicit:** In `hpt-axis` (`p-THYROSIM` `p[31] = 219.7`) and `t2d-ir` (meals + circadian dawn), the steady state is a **24-hour periodic orbit**, not a fixed point. Both autonomous and Poincaré/periodic-orbit modes (closure $< 10^{-7}$, Floquet $\rho_{\max} < 1$) must be declared upfront.
- **Discrete Numerical Artifacts & Solver Floors:**
  - `t2d-ir` `v0.3.0` discovered that a 1-minute discrete `argmin` jump (`112 → 113 min`) injected spurious curvature into finite-difference (FD) sensitivities—fixed via continuous root-finding (`brentq` in `periodic_audit.py`).
  - `t2d-ir` `v0.3.1` hit BDF `rtol=1e-11` FD cancellation on near-zero states (fixed with `rel_step = 5e-4`).
  - `cholesterol` `v0.4.1` extended multistart horizon from `5,000 d` to `6,500 d` to push `max_dMdt` from `3.52e-6` to `8.57e-8`, which may have masked an `rtol=atol=1e-10` tolerance floor on `3e5 mg` states—highlighting the need for **tolerance-sweep checks** at fixed horizon.
- **Overclaiming Uniqueness / Global Stability:**
  - `cholesterol` question doc cited Thomas's rule to claim "theory predicts a globally unique attractor" despite Hill switches and a $C^1$ kink at `f_FC = 0.25`. `t2d-ir` claimed "globally monostable" from 100 LHS starts. Standards must enforce exact scope language: *"no multistability observed across N=… starts and continuation over [a, b]."*
- **Unit & Scale Consistency:**
  - `hpt-axis` `case01` (`26b02cb`) initially built TSH 95% CIs on the log scale instead of linear-scale CIs transformed to log; `t2d-ir` `v0.4.x` used `max_Re_lambda < -1e-4` without units ($\text{d}^{-1}$ vs $\text{min}^{-1}$). Every threshold and summary column needs explicit units.

---

### C. Parameter Provenance, Benchmarking & Cross-Model Coupling

- **Errata Audits Before Coding:** `hpt-axis` (`references/markdown/2026-11-15-hpt-axis-prior-work-survey.md`) caught 4 published paper errata (Wolff Table S4 units, Hoermann table vs. R script `gdp`, p-THYROSIM circadian term) before implementation. Worth making a formal pre-implementation step.
- **Citation & Checksum Integrity:**
  - `t2d-ir` `v0.2.0`–`v0.4.0` mixed SHA-256 headers with 40-char git blob hashes, and several frozen checksum entries did not match the blobs at their freeze commits. `Saini 1995` had conflicting PMIDs (`7649065` vs `28769263`).
  - `hpt-axis` manuscript calibration targets (`Kim2013`, `Gullo2017`, `Yoshihara2018`) were missing from `references/markdown/` and `references/pdfs/`.
  - **Rule:** Every calibration/validation target and parameter prior needs a verified citation key, provenance tag (retrieved vs. unverified), and single hash standard (SHA-256).
- **Cross-Model Interface Contracts (`hpt_to_cholesterol_v050.md`):**
  - Structuring `docs/interfaces/hpt_to_cholesterol_v050.md` as schema + units + bounded Hill provenance + `f_k(1.0) = 1.0` euthyroid invariant + R integration snippet + JSON manifest (`results/inv2/exports/cholesterol_forcings/*.json`) was a major success.
  - *Gaps to fix:* `t2d-ir` imported `../hpt-axis/src` via `sys.path` without pinning a commit SHA or declaring it in `pyproject.toml`; `hpt_to_cholesterol_v050.md` referenced consumer by local path and had stale producer version (`v0.2.0-dev` vs `0.3.2-dev`). Also, `t2d-ir` `v0.4.0` → `v0.4.1` showed that coupling strength (`max|L|` dropping 180× from `0.1065` to `0.000584`) depends heavily on feedback normalization (`GT/(p50·bT)` and `p50_scale^(1/p[52])`).

---

### D. Reproducibility, Versioning & Polyglot Tooling

- **Polyglot Stack (`uv` + `renv` + Quarto):** `pyproject.toml`/`uv.lock` (Python ≥ 3.12) and `renv.lock` (R 4.5.3) worked well in `hpt-axis` and `cholesterol`. In `t2d-ir`, `renv.lock` was copied over but never used (vestigial), and `uv run --no-sync` vs `uv run` varied across preregs.
- **Semantic Versioning & Worktree Hygiene:** User mandated semantic versioning (`v0.2.0`, `v0.3.0`, etc.) and git worktrees (`cholesterol` session `a6121f9a`, msg 38). In practice, only `v0.2.0` was tagged in `cholesterol`/`hpt-axis` and zero tags in `t2d-ir`; stale worktrees (`.worktrees/0.3.0-dev`, `0.4.0-dev`, `0.5-dev`) lingered after merge, and `t2d-ir` copy-forked `02_run_confirmatory_suite_v*.py` across 7 versions instead of parameterizing one runner.
- **Windows / PowerShell Portability:** `prereg.sh` required Git Bash path normalization (`a9ebfbc`), and bash-only commands (`head`, `cut`, `cat`) fail in Windows PowerShell 5.1. Standards and helper scripts should be Python or cross-shell safe.
- **Data Privacy:** `hpt-axis` `data/raw/patient_tsh_ft4_anonymized.csv` and `references/markdown/2026-12-04-*.md` contained dated personal clinical series (quasi-identifiers). A clear rule is needed to separate private clinical inputs (gitignored or encrypted) from public/shareable repos.

---

### E. Documentation, Visualization & Review

- **Versioned Mermaid Diagram Atlases:** Originated from user frustration with unreadable single-page diagrams (`cholesterol` sessions `c9ec4f78`, `44158e48`; `hpt-axis` `39a1d17b`; `t2d-ir` `63d19b61`). Key technical lessons learned:
  - Split large models into a system overview + 1 page per compartment.
  - Use `mermaid-format: svg` (not `js`), `htmlLabels: true`, `wrappingWidth: 600`, neutral/high-contrast theme, and quote edge labels for Mermaid v11.12.
  - **Avoid nested `direction TB` subgraphs inside `flowchart LR`** (causes vertical stacking and tiny fonts).
  - Keep historical snapshots (`*-v0.x.qmd`) rather than overwriting in place.
- **Single-Source Symbol Registry (`src/config/model_symbols.csv`):** Schema `symbol,category,units,default,description,diagram_page` worked cleanly in `hpt-axis` (102 rows) and `t2d-ir` (144 rows) when rendered programmatically in Quarto, but drifted when `src/` changed without an automated coverage check (`hpt-axis` 21 vs 23 states; `cholesterol` header-only CSV).
- **Quarto HTML Rule:** `render-markdown-reviews.md` (`quarto render <file> --to html` with `*.html` and `/_output/` gitignored) kept git diffs clean (0 tracked `.html` files across all 3 repos), though `_freeze/` was inconsistently ignored and newer markdown notes (`hpt-axis` 11-22, 12-04) missed rendering.
- **Prose Numbers & Red-Team Reviews:** Red-team reviews caught real errors (`cholesterol` `21b457e` fixed hand-typed Jensen $\gamma$ values, `HFC` state classification, and symbol names), and user reviews caught clinical/notation issues (`t_k+/-`, `mcg/day` vs `mg/day`, discrete tablet steps `12.5`/`25 mcg`, single-step titration). However, red-team reports themselves were sometimes not archived in the repo (`cholesterol` `F-01..F-08`), and hand-typed prose numbers drifted from CSVs.

---

## 3. Agent Orchestration & Transcript Friction Highlights

Across the **41 matched Antigravity sessions** (`cholesterol`: 13, `hpt-axis`: 12, `t2d-ir`: 16), the user repeatedly steered the agent toward:
1. **Cost & Model Routing:** Prompted creation of `oc_subagents` (`cholesterol` `194355ab`) and `AGENTS.md` rules requiring `Model: "flash"` / `flash_lite` for exploration/literature tasks—yet users still had to remind the agent (`t2d-ir` `63d19b61` msg 23, `hpt-axis` `abb975e0` msg 4).
2. **Domain-Expert Corrections on Modeling Assumptions:** Users caught unrealistic clinical/physical assumptions that agents introduced silently—e.g., continuous LT4 dosing (`143.24 mcg/day`) instead of discrete tablet ladders (`12.5`/`25 mcg/day`), 2-rung jumps instead of 1-rung clinical steps, unverified cubic polynomial extrapolation, and `references/` being polluted with agent-authored reviews instead of external literature (`cholesterol` `8e3e7470` msg 2).
3. **Rule Activation Pattern:** In transcripts, `using-science-superpowers.md` (8 reads) and `opencode_delegation.md` (11 reads) dominated, while domain modeling skills (`tellurium`, `pkpd-modeling`, `uncertainty-and-units`, `sympy`) were read only once each—confirming that **passive skill catalogs are under-utilized unless pointed to by a concise `AGENTS.md` workflow router**.

---

## 4. Inventory of Existing `.agents/` Skills & Rules (All 3 Repos)

| Category | Files | Count | Origin | Status Across 3 Repos |
| :--- | :--- | :---: | :--- | :--- |
| **Project Rules** | `AGENTS.md` | 1 | Custom (evolved per repo) | **Diverged** (core shared + project-specific dynamical rules) |
| **Shared `.agents/rules/`** | `using-science-superpowers.md`, `render-markdown-reviews.md`, `model-release-checklist.md` | 3 | `science-superpowers` + Custom | **100% Identical** across all 3 |
| **Methodology Skills** | `using-science-superpowers`, `framing-research-questions`, `surveying-prior-work`, `designing-the-analysis`, `preregistering-analysis`, `establishing-feasibility-first`, `executing-analysis`, `subagent-driven-analysis`, `dispatching-parallel-investigations`, `investigating-anomalous-results`, `verifying-results-before-claiming`, `receiving-critical-review`, `requesting-red-team-review`, `reporting-and-archiving-findings`, `writing-science-skills` | 15 | `K-Dense-AI/science-superpowers` | **100% Identical** across all 3 |
| **Custom / Adapted Process Skills** | `setting-up-reproducible-analysis`, `statistical-reviewer`, `clinical-trial-simulation` | 3 | Custom / adapted | **100% Identical** across all 3 |
| **Domain / Tooling Skills** | `pkpd-modeling`, `pkpd-translation`, `tellurium`, `sympy`, `uncertainty-and-units`, `13c-metabolic-flux`, `cobrapy`, `quarto-authoring`, `bio-reporting-quarto-reports` | 9 | `K-Dense-AI/scientific-agent-skills` | **100% Identical** across all 3 |
