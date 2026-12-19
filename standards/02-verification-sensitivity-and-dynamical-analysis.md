---
id: standard-02
title: Verification, Sensitivity & Dynamical Analysis for ODE and Stochastic Models
status: draft
version: 0.1.0
applies_to: [ode-models, discrete-time-stochastic-models, population-genetics-models, equilibrium-and-stability-analysis, sensitivity-and-elasticity-analysis]
related_adrs: [ADR-0004]
---

# Standard 02: Verification, Sensitivity & Dynamical Analysis for ODE and Stochastic Models

## 1. Purpose & Scope

This standard defines how a model is checked before its results are interpreted, how its equilibria, periodic orbits, and stochastic summaries are analyzed, and how sensitivity and elasticity are computed and reported.

**Verification** asks whether the code solves the specified equations correctly. It is checked against analytic results, independent numerical references, conservation laws, and parity tests. Verification never uses observed data.

**Validation** asks whether the right equations match observations for the COU. It is governed by Standards 01 and 03, not by this standard.

**Scope**

- §4.1: continuous-time ODE verification and dynamics.
- §4.2: discrete-time stochastic and population-genetics verification and analysis.
- §4.3: the model-agnostic tiered sensitivity and elasticity hierarchy, which applies to both model classes.
- §4.4: scope language for uniqueness, stability, and extinction claims.

Normative keywords follow RFC 2119.

## 2. Desired Outcomes

- **O1.** A model passes an explicit, automated verification suite before any result is interpreted.
- **O2.** Equilibria, periodic orbits, and stochastic summaries are declared as their own objects and computed with the correct method and units.
- **O3.** Sensitivity methods are chosen along a documented path from cheapest sufficient method to most robust, with diagnostics that say when to escalate.
- **O4.** Claims about uniqueness, stability, or extinction are limited to what was actually tested.

## 3. Rationale & Project Evidence

### 3.1 Verification is separate from validation

`cholesterol` `v0.4.2` (`592b495`) added a denominator regularization (`+1.0 mg`). That broke parity with `v0.3.1` at `LPA = 0` (`3.38e-12` → `6.70e-2`). A parity canary (AC-02.13) run at commit time is the check that would catch this class of change. Verification must therefore run on every change, independent of any validation dataset.

### 3.2 ODE evidence

- **Conservation and clamps.** `cholesterol` Stage-1 anomaly work found a `max(HDL_CE, 1e-9)` clamp that created a `-3.67e-10 mg/d` mass sink. It was fixed by setting the clamp to `0.0`. The mass-balance check in AC-02.1 targets exactly this failure.
- **Overflow and domain guards.** `hpt-axis` (`d56ddaa`) required overflow-safe Hill helpers and positive domain guards on cubic polynomials. A user review also flagged polynomial extrapolation outside fitted bounds.
- **Solver floors.** `cholesterol` `v0.4.1` extended the multistart horizon from `5,000 d` to `6,500 d` to push `max_dMdt` from `3.52e-6` to `8.57e-8`. That change may have hidden an `rtol = atol = 1e-10` tolerance floor on `3e5 mg` states. Tolerance must be swept at fixed horizon before any horizon change.
- **Finite-difference cancellation.** `t2d-ir` `v0.3.1` hit cancellation in BDF finite-difference sensitivities on near-zero states at `rtol = 1e-11`. It was fixed with `rel_step = 5e-4`.
- **Discrete argmin artifacts.** `t2d-ir` `v0.3.0` found that a 1-minute discrete argmin jump (`112 → 113 min`) injected spurious curvature into finite-difference sensitivities. The fix was continuous root-finding with `brentq` in `periodic_audit.py`.
- **Singularities and conditioning.** `cholesterol` Stage-1 found an `LCAT_null` `(0, 0)` rational singularity in φ_TG: `cond(J) = 2.25e15`, versus `≤ 2.20e7` in the interior.
- **Equilibrium type.** In `hpt-axis` (`p-THYROSIM`, `p[31] = 219.7`) and `t2d-ir` (meals plus circadian dawn forcing), the steady state is a 24-hour periodic orbit, not a fixed point. The equilibrium type must be declared up front.
- **Scope overclaiming.** A `cholesterol` question document used Thomas's rule to claim a globally unique attractor, despite Hill switches and a C¹ kink at `f_FC = 0.25`. `t2d-ir` claimed "globally monostable" from 100 LHS starts.
- **Units.** `t2d-ir` `v0.4.x` used `max_Re_lambda < -1e-4` with no units, leaving `d⁻¹` and `min⁻¹` ambiguous.

### 3.3 Discrete-time stochastic and population-genetics evidence

The mined projects are mechanistic ODE models, so this subsection has **no in-repo incident yet**. The checks below are derived from standard population-genetics theory and from the gap analysis (`research/02-external-standards-and-gap-analysis.md`, §1 rows 4 and 5). They are normative from adoption, and each must be exercised by a first project before the standard leaves draft status.

### 3.4 Sensitivity evidence

- `cholesterol` `AGENTS.md` mandates first- and second-order partial derivatives: elasticity ε and curvature γ for Jensen's inequality.
- `cholesterol` `21b457e` replaced hand-typed Jensen γ values with computed ones. Hand-typed derivatives drift.
- `t2d-ir` Stage-2 preregistrations (`v0.4.x`) dropped the mandated first- and second-order sensitivity checks and the 24-hour AUC and dawn-slope checks from their criteria, even though `AGENTS.md` required them. Mandated metrics must survive into preregistered criteria (AC-02.12).

The tiers in §4.3 follow from cost. Exact derivatives are preferred. Monte Carlo with a metamodel is the default. Variance-based indices are the fallback. Screening runs first only when the model is too expensive for the other methods.

### 3.5 Honest scope language

The phrase "no multistability observed across N starts and continuation over [a, b]" is the form the evidence supports. The `cholesterol` and `t2d-ir` overclaims in §3.2 show why the stronger wording is prohibited without proof.

## 4. Verification & Acceptance Criteria

### 4.1 ODE verification and dynamics

- **AC-02.1 Mass balance.** For any model with a conserved quantity, the balance residual (states plus cumulative fluxes minus inputs) MUST be reported in the conserved quantity's units (e.g., `mg`, `mol`). It MUST stay within `max(atol, rtol × total mass)` over the horizon.
- **AC-02.2 No hidden clamps.** Physically non-negative states MUST NOT be clipped inside the right-hand side with `max(x, ε)`. If a clamp is required for numerical safety, it MUST be logged, with the largest magnitude clipped reported, and the conservation check MUST be re-run with the clamp removed.
- **AC-02.3 Overflow-safe nonlinearities.** Hill-type terms MUST use a split form that never raises a ratio above 1 to a large power. For `r = x/K`: evaluate `r^n / (1 + r^n)` when `r ≤ 1`, and `1 / (1 + r^(-n))` when `r > 1`. Polynomial or cubic fits MUST be evaluated only inside their fitted interval. Outside it, the model MUST either raise an error or clamp with a logged flag, and the flag count MUST be reported.
- **AC-02.4 Tolerance sweep at fixed horizon.** At fixed horizon and initial conditions, QoIs MUST be recomputed at `rtol ∈ {1e-6, 1e-8, 1e-10, 1e-12}`, with `atol` set per state as `rtol × (characteristic scale of that state, with units)`. The QoI change between the two tightest settings MUST be smaller than the acceptable error in the COU (Standard 01). A horizon change MUST NOT be used to resolve a tolerance failure. Run the sweep first.
- **AC-02.5 Finite-difference step.** Finite-difference Jacobians and sensitivities MUST report their relative step. Results MUST agree within tolerance for two steps that differ by at least 10×. Near-zero states MUST use a scaled step.
- **AC-02.6 Continuous extrema and events.** Extrema, event times, and threshold crossings MUST be located by continuous root-finding (e.g., `brentq` on the derivative or on the event function over a bracket), not by minimizing over a discrete time grid. A grid MAY be used for plotting only. Event times MUST be reported in stated time units (`min` or `d`).
- **AC-02.7 Declared equilibrium object.** Each analysis MUST declare its equilibrium object as one of:
  - `fixed_point`;
  - `periodic_orbit(T)`, with `T` and its units, and whether the system is autonomous or T-periodic forced;
  - `none (transient only)`.
- **AC-02.8 Fixed-point stability.** Jacobian eigenvalues at a fixed point MUST be reported with units (`d⁻¹` or `min⁻¹`). Stability requires `max Re(λ) < 0`. Any margin threshold (e.g., `-1e-4`) MUST carry units and be justified in the analysis.
- **AC-02.9 Periodic-orbit stability (Floquet).** For a periodic orbit of period `T`:
  1. shooting closure `‖x(T) − x(0)‖`, computed in scaled and unit-explicit form, MUST be `< 1e-7`;
  2. the monodromy matrix `M = Φ(T)` MUST be computed from the variational equations, and its multipliers reported;
  3. stability requires `ρ_max < 1`. For an autonomous flow, one multiplier is trivially 1 along the flow direction. Exclude that one from `ρ_max`, and report `|μ_trivial − 1|` as an additional closure check. For a T-periodic forced system, all multipliers are included.
- **AC-02.10 Conditioning.** The 2-norm condition number of the Jacobian, `cond(J)` (dimensionless), MUST be reported at each reported equilibrium. Points above the analysis threshold MUST be flagged. The project default is `2.20 × 10^7`, from the `cholesterol` Stage-1 audit. Flagged points MUST NOT serve as headline results without a note. Singular boundaries (e.g., `(0, 0)` rational singularities) MUST be excluded from the grid or handled explicitly.
- **AC-02.11 Multistart and continuation.** Each analysis MUST report the number of starts N, the sampling scheme (e.g., LHS over a stated box in stated units), and the continuation range `[a, b]` of the bifurcation parameter (with units).
- **AC-02.12 Mandated sensitivity survives into criteria.** Any sensitivity or dynamical metric mandated by project `AGENTS.md` or by this standard MUST appear in the preregistered criteria. Dropping it between versions is a deviation under Standard 01 AC-01.7.
- **AC-02.13 Parity canary.** Projects with two implementations (e.g., R and Python) MUST include a canary scenario: small, fast, fixed parameters, fixed horizon, with a declared tolerance. The canary MUST run in the verification suite and in every freeze check. A canary failure blocks freeze.
- **AC-02.14 Machine-readable suite.** The verification suite MUST run from one non-interactive command and write a pass/fail table (CSV or YAML) with each check's tolerance and units.

### 4.2 Discrete-time stochastic and population-genetics verification

- **AC-02.15 Probability simplex.** Every transition matrix, genotype-frequency vector, and categorical distribution MUST have entries in `[0, 1]` and sum to 1 within `1e-12`. Check at construction and after each normalization.
- **AC-02.16 Non-negativity and integer states.** Population counts MUST be non-negative integers. An operation that would produce a negative count MUST raise an error, not clip. Probabilities passed to binomial or multinomial samplers MUST be verified to lie in `[0, 1]`.
- **AC-02.17 Discrete conservation.** For each replicate and time step, the change in population MUST equal births − deaths + immigration − emigration (individuals per step). The balance MUST hold exactly under integer arithmetic.
- **AC-02.18 Deterministic-limit check.** As the noise or population-size parameter approaches its limit (e.g., `N → ∞` or demographic variance → 0), the stochastic mean MUST converge to the deterministic recursion or ODE within Monte Carlo standard error (AC-02.22) at each reported time.
- **AC-02.19 Analytical special cases.** Each stochastic model MUST include tests against at least one closed-form result that applies to its regime:
  - **Hardy-Weinberg:** one generation of random mating from allele frequency `p` gives genotype frequencies `p²`, `2pq`, `q²` in expectation. Simulated frequencies MUST agree within MC SE.
  - **Wright-Fisher:** per-generation variance of the allele-frequency change is `p(1−p)/(2N)` for `N` diploid individuals. Expected heterozygosity is `H_t = H_0 (1 − 1/(2N))^t`. The neutral fixation probability equals the initial frequency `p_0`.
  - **Leslie matrix:** the dominant eigenvalue `λ` equals the deterministic long-run growth rate, and the stable age distribution is the normalized right eigenvector. The simulated growth rate `(1/t) log(N_t / N_0)` MUST converge to `log λ`.
  - **Galton-Watson branching (if used):** the simulated extinction probability matches the smallest non-negative root of `G(s) = s`, where `G` is the offspring generating function.
- **AC-02.20 RNG seeds and independent streams.** Each replicate MUST draw from a stream derived from a recorded root seed. In Python, use `numpy.random.SeedSequence(root).spawn(R)` with one generator per child. In R, use `RNGkind("L'Ecuyer-CMRG")` with `parallel::nextRNGStream` for parallel streams. Re-running the same code with the same root seed on the same platform MUST reproduce outputs bitwise. Cross-platform agreement MUST be checked statistically within MC SE, not bitwise.
- **AC-02.21 Absorbing states and censoring.** Absorbing states (extinction `N = 0`; fixation at `p ∈ {0, 1}`) MUST be explicit in code and outputs. Replicates that are not absorbed by the horizon MUST be counted and reported as censored. They MUST NOT be counted as survivors without a stated convention. Conditional summaries (e.g., time to extinction given extinction) MUST report the number of absorbed replicates.
- **AC-02.22 Monte Carlo error and replicate sizing.**
  - For a proportion `p̂` (extinction, fixation, threshold crossing), report `SE = sqrt(p̂ (1 − p̂) / R)`.
  - For a mean, report `SE = s / sqrt(R)`.
  - For a target absolute half-width `ε` at 95% confidence, `R ≥ z² p(1 − p) / ε²`, with `z = 1.96`. For `p = 0.5` and `ε = 0.01`, `R ≥ 9,604`. Estimate `p` from a pilot run, or use `p = 0.5` as the worst case.
- **AC-02.23 Stationary versus transient.** A stationary distribution MUST be claimed only after a convergence diagnostic. Suitable diagnostics are a total-variation distance `0.5 Σ|p − q|` between successive windows below a declared threshold, or agreement across independent seeds. Transient summaries MUST be labelled with their time index. The burn-in length MUST be reported.
- **AC-02.24 Jensen gap.** When a deterministic model stands in for a stochastic one, the gap `D_J = E[f(X)] − f(E[X])` MUST be reported for each QoI `f`, with MC SE. For convex `f`, `D_J ≥ 0`. Where Tier 0 curvature is available, the sign MUST agree with it.

### 4.3 Tiered sensitivity and elasticity hierarchy

Definitions: for an input `θ` and QoI `y`, the elasticity is `ε_θ = (∂y/∂θ)(θ/y)`, which is dimensionless. Where `y = 0`, report the absolute sensitivity `∂y/∂θ` (with units) and say so. Second-order curvature γ is the second derivative used in Jensen's inequality. Tiers are applied in order. Escalate only when the diagnostics in the current tier fail.

- **AC-02.25 Tier 0: Analytic / implicit function theorem.** When a QoI is an equilibrium `x*(θ)` solving `F(x*, θ) = 0` with nonsingular `J_x = ∂F/∂x`, the first derivative MUST be computed by the implicit function theorem: `dx*/dθ = −J_x⁻¹ ∂F/∂θ`. Differentiate again for the second derivative. Elasticities and Jensen curvature γ MUST be computed this way where tractable, and cross-checked against finite differences (AC-02.5). Tier 0 MUST be attempted before higher tiers for any equilibrium QoI.
- **AC-02.26 Tier 1: Default, Monte Carlo with interaction-capable metamodel.** When Tier 0 is intractable, sample parameters from their declared distributions (Standard 03 provenance), evaluate the QoI on the sample, fit an interaction-capable metamodel (polynomial with interaction terms, GAM with tensor terms, or Gaussian process), and derive sensitivities and elasticities from the metamodel. Required diagnostics:
  - out-of-sample error on a held-out sample within the COU acceptable error, reported with R² or Q²;
  - residual checks with no systematic pattern against fitted values (or a documented transformation);
  - linearity check: if a linear summary is reported, its R² must be within a declared margin of the interaction metamodel's, otherwise report only interaction-based indices;
  - sample size of at least 10 times the number of metamodel terms, or a justified GP length-scale fit.

  If any diagnostic fails, escalate to Tier 2 and record the failure.
- **AC-02.27 Tier 2: Fallback, Sobol' indices.** When metamodel diagnostics fail, estimate first-order `S_i` and total-order `S_Ti` with Saltelli-style sampling (`N(k + 2)` evaluations for `k` inputs) and bootstrap confidence intervals. Check that `0 ≤ S_i ≤ S_Ti ≤ 1` within CI and that `Σ S_i ≤ 1` within CI. If `S_Ti` is much larger than `S_i`, the interactions are material and MUST be reported. Indices are valid only for the QoI and input distributions used.
- **AC-02.28 Tier 3: Morris pre-screen for compute-intensive models.** The Tier 3 label marks a pre-screen that runs *before* Tiers 1 and 2 when triggered. It is not a fallback. Trigger: one model evaluation at the replicate count needed for Tier 1 or Tier 2 takes more than 10 minutes per 1,000 replicates. Run Morris Elementary Effects with `r` trajectories (typically 10 to 50), using `r(k + 1)` evaluations. Report `μ*` (mean of absolute elementary effects) and `σ` for each input, in QoI units per input unit. Only inputs whose `μ*` exceeds the declared threshold MAY advance to Tiers 1 and 2. Screened-out inputs MUST be held at nominal values, and that choice MUST be stated. Large `σ` relative to `μ*` indicates nonlinearity or interactions.
- **AC-02.29 Escalation log.** Each sensitivity analysis MUST record the tier used, the reason for it, and every diagnostic result. Sensitivity indices MUST NOT be reported without their tier label.

### 4.4 Scope language

- **AC-02.30** Claims about uniqueness, global stability, or absence of multistability MUST use the form: *"no multistability observed across N = … starts and continuation over [a, b] (units)."* Phrases such as "globally unique" or "globally monostable" are prohibited unless the document states a proof.
- **AC-02.31** Every stochastic claim MUST state the replicate count `R`, the seed convention, the horizon, and the absorbed and censored counts.

## 5. Non-Goals & Anti-Patterns

**Non-goals**

- Formal proof systems. Stated scope language is sufficient.
- Mandating Sobol' indices for every study. Tiers 0 and 1 are the default.
- Mandating stochastic models for questions that are deterministic in substance.
- Replacing validation. Passing this standard says nothing about whether the model matches observations.
- Mandating SBML or SED-ML serialization for scripts that already pass these checks.

**Anti-patterns**

- Hiding a clamp (`max(x, 1e-9)`) so that a conservation check passes.
- Changing the horizon to resolve a tolerance failure (`cholesterol` `v0.4.1`).
- Locating event times with an argmin over a discrete grid (`t2d-ir` `v0.3.0`).
- Reporting Jacobian eigenvalues or thresholds without units.
- Writing "globally unique" or "globally monostable" without proof.
- Hand-typing derivatives or Jensen curvature values.
- Running Morris screening on models cheap enough for Tier 1 directly.
- Reporting Sobol' indices without the `Σ S_i ≤ 1` check.
- Comparing stochastic output bitwise across platforms.
- Treating censored replicates as survivors.
- Shipping a metamodel without its diagnostics.
- Reporting a transient distribution as stationary.
