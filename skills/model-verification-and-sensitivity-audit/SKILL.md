---
name: model-verification-and-sensitivity-audit
description: Step-by-step runbook for Standard 02 verification and sensitivity checks. Covers continuous ODE models (mass balance, clamps, tolerance sweeps, Jacobian and Floquet stability, brentq event location, multistart scope language) and discrete-time stochastic or population-genetics models (simplex and conservation checks, analytic limits such as Hardy-Weinberg, Wright-Fisher, and Leslie, RNG streams, Monte Carlo error). Includes the four-tier sensitivity hierarchy with escalation logs. Use after building a model and before interpreting or freezing its results.
metadata:
  version: "0.1.0"
---

# Model verification and sensitivity audit

This runbook carries out `standards/02-verification-sensitivity-and-dynamical-analysis.md` in order. Each step names its acceptance criterion (AC-02.x). Read these first:

- `standards/01-modeling-lifecycle.md`: Context of Use, labels, and risk tiers.
- `standards/03-parameter-provenance-and-calibration.md`: parameter distributions for sensitivity inputs.
- `skills/mechanistic-prereg-and-freeze/SKILL.md`: the freeze step, after this audit passes.

Verification never uses observed data. Validation is a separate question. Passing this audit says nothing about whether the model matches observations (Standard 02 §5).

Results from this audit are `exploratory` unless they come from a frozen Mode 2 scenario. Label every table and figure (AC-01.2).

## 0. Declare the objects before computing anything

- **Equilibrium object (AC-02.7).** Choose exactly one: `fixed_point`; `periodic_orbit(T)` with `T` and its unit, marked autonomous or T-periodic forced; `stochastic_stationary` or `stochastic_transient` with the time index; or `none (transient only)`.
- **QoIs and conserved quantities.** Give each QoI and each conserved quantity a unit. Mass balance is reported in the conserved quantity's unit (AC-02.1).
- **Threshold units.** Every eigenvalue or margin threshold carries its unit, for example `max Re(λ) < 0 [d^-1]` (AC-02.8).
- **Scope language (AC-02.30).** Write only: *"no multistability observed across N = `<int>` starts and continuation over `[<a>, <b>] <units>`."* Do not write "globally unique" or "globally monostable" without a stated proof.

## 1. Continuous ODE models

### 1.1 Mass balance (AC-02.1)

Compute `residual(t) = states(t) + cumulative fluxes(t) − inputs(t)` in the conserved unit. Pass if `max |residual| ≤ max(atol, rtol × total mass)` over the horizon.

### 1.2 Clamp audit (AC-02.2)

- Search the right-hand side for `max(`, `min(`, `clip`, and `np.maximum` applied to states.
- Log every clamp with its location and the largest magnitude it clips.
- Remove the clamp, rerun 1.1, and report the result. A clamp that makes 1.1 pass only while it is present is a failure.

### 1.3 Nonlinearity guards (AC-02.3)

- Hill terms use the split form, so no ratio above 1 is raised to a large power. Scalar form shown. For arrays, use boolean masks on the same two branches:

  ```python
  def hill_fraction(x, K, n):
      """x >= 0 and K > 0 in the same units; n [-]; returns [-]."""
      r = x / K
      if r <= 1.0:
          rn = r ** n
          return rn / (1.0 + rn)
      return 1.0 / (1.0 + r ** (-n))
  ```

- Polynomial or cubic fits are evaluated only inside their fitted interval. Outside it, either raise an error or clamp with a logged flag. Report the flag count.

### 1.4 Tolerance sweep at fixed horizon (AC-02.4)

Run the QoI at each tolerance with the horizon fixed:

```python
from scipy.integrate import solve_ivp

results = {}
for rtol in (1e-6, 1e-8, 1e-10, 1e-12):
    atol = rtol * state_scale          # state_scale: characteristic value per state, in its unit
    sol = solve_ivp(rhs, (0.0, horizon), x0, method="Radau", rtol=rtol, atol=atol)
    results[rtol] = qoi(sol)
change = abs(results[1e-10] - results[1e-12])   # must be below the COU acceptable error
```

If the change is too large, fix the tolerance or the solver. Do not change the horizon to make it pass (`cholesterol` `v0.4.1` anti-pattern).

### 1.5 Finite-difference steps (AC-02.5)

- Prefer Tier 0 derivatives (section 3) when available.
- Otherwise use a scaled central step: `h_i = rel_step × max(|x_i|, x_scale_i)`. Near-zero states need the scale term.
- Compare two steps that differ by at least 10×. Results must agree within tolerance. Report `rel_step` in `[-]`.

### 1.6 Event times and extrema (AC-02.6)

- Locate roots with `scipy.optimize.brentq(f, a, b, xtol=...)`, where `f` is the event function, or `dx/dt` for an extremum. The bracket `[a, b]` must change sign.
- Do not take an argmin over a time grid. A grid is for plots only.
- Report event times with units `min` or `d`.

### 1.7 Fixed-point stability and conditioning (AC-02.8, AC-02.10)

```python
import numpy as np

J = jacobian(x_star)              # analytic, or finite differences from 1.5
lam = np.linalg.eigvals(J)        # units: 1/[model time unit]
cond = np.linalg.cond(J, 2)       # [-]
stable = lam.real.max() < 0.0     # margin threshold, if any, carries its unit
```

- Flag any point with `cond` above the project threshold. The default is `2.20e7 [-]`. Flagged points cannot be headline results without a note.
- Exclude singular boundaries, such as a `(0, 0)` rational singularity, from the grid or handle them explicitly.

### 1.8 Periodic orbit and Floquet stability (AC-02.9)

1. **Shooting closure.** Compute `‖x(T) − x(0)‖` in scaled, unit-explicit form. Pass if it is below `1e-7 [-]`.
2. **Monodromy.** Integrate the variational equations alongside the state, with `Φ(0) = I`. Then `M = Φ(T)`.

   ```python
   def augmented(t, y, n, rhs, jac):
       x, Phi = y[:n], y[n:].reshape(n, n)
       return np.concatenate([rhs(t, x), (jac(t, x) @ Phi).ravel()])

   y0 = np.concatenate([x0, np.eye(n).ravel()])
   sol = solve_ivp(augmented, (0.0, T), y0, args=(n, rhs, jac), method="Radau", rtol=rtol, atol=atol)
   M = sol.y[n:, -1].reshape(n, n)
   ```

3. **Multipliers.** Compute `mu = np.linalg.eigvals(M)` and report every multiplier.
   - Autonomous flow: one multiplier is trivially 1 along the flow. Remove the one closest to 1, report `|μ_trivial − 1|` as a closure check, and take `ρ_max` over the rest.
   - T-periodic forced system: use all multipliers.
   - Stable if `ρ_max < 1 [-]`.

Declare the period `T` with its unit in the scope statement.

### 1.9 Multistart and continuation (AC-02.11, AC-02.30)

- Sample starting points with Latin hypercube over a stated box, in stated units:

  ```python
  from scipy.stats import qmc
  unit = qmc.LatinHypercube(d=k, seed=root_seed).random(N)
  starts = lower + unit * (upper - lower)   # box bounds in parameter units
  ```

- Record N, the sampling scheme, the box, and the continuation range `[a, b]` of the bifurcation parameter, with units.
- Write the "no multistability observed" sentence only after every start has converged under the stated criterion, and name that criterion.

### 1.10 Parity canary (AC-02.13)

When two implementations exist (for example, R and Python), run a small, fast canary with fixed parameters, fixed horizon, and a declared tolerance. A canary failure blocks freeze.

### 1.11 Machine-readable suite (AC-02.14)

Write one table with one row per check. Columns: `check`, `AC`, `tolerance`, `tolerance_unit`, `value`, `value_unit`, `result` (`pass`, `fail`, or `not run`). A check that was not run is reported as `not run`, never omitted or marked as passed.

## 2. Discrete-time stochastic and population-genetics models

### 2.1 Simplex and integer states (AC-02.15, AC-02.16)

- Every transition matrix, genotype-frequency vector, and categorical distribution has entries in `[0, 1]` and sums to 1 within `1e-12`. Check at construction and after each normalization.
- Population counts are non-negative integers. An operation that would make a count negative raises an error. It must not clip.
- Probabilities passed to binomial or multinomial samplers are verified to lie in `[0, 1]`.

### 2.2 Discrete conservation (AC-02.17)

For each replicate and step: `ΔN = births − deaths + immigration − emigration`, individuals per step, checked exactly with integer arithmetic.

### 2.3 Deterministic limit (AC-02.18)

As the population size `N` grows or demographic variance goes to 0, the stochastic mean must match the deterministic recursion or ODE within MC SE (2.7) at each reported time.

### 2.4 Analytic special cases (AC-02.19)

Each stochastic model needs at least one test against a closed form for its regime:

- **Hardy-Weinberg.** One generation of random mating from allele frequency `p` gives genotype frequencies `p²`, `2pq`, `q²` in expectation. Simulated frequencies must agree within MC SE.
- **Wright-Fisher.** For `N` diploid individuals, the per-generation variance of the allele-frequency change is `p(1 − p)/(2N)`. Expected heterozygosity is `H_t = H_0 (1 − 1/(2N))^t`. The neutral fixation probability equals `p_0`.
- **Leslie matrix.** The dominant eigenvalue `λ` equals the deterministic long-run growth rate. The stable age distribution is the normalized right eigenvector. The simulated `(1/t) log(N_t / N_0)` converges to `log λ`.
- **Galton-Watson (if used).** The simulated extinction probability matches the smallest non-negative root of `G(s) = s`, where `G` is the offspring generating function.

### 2.5 RNG streams (AC-02.20)

Derive one independent stream per replicate from a recorded root seed. The root seed is the scenario's `rng_seed`:

```python
import numpy as np

root = np.random.SeedSequence(rng_seed)
rngs = [np.random.default_rng(child) for child in root.spawn(n_replicates)]
```

- Same code, same root seed, same platform: outputs must match bitwise.
- Across platforms, check agreement statistically within MC SE, never bitwise.

### 2.6 Absorbing states and censoring (AC-02.21)

- Make absorbing states explicit in code and in output: extinction `N = 0`, or fixation at `p ∈ {0, 1}`.
- Count absorbed and censored replicates. A replicate not absorbed by the horizon is censored. Never count censored replicates as survivors without a stated convention.
- Report the absorbed count next to every conditional summary, such as time to extinction given extinction.

### 2.7 Monte Carlo error and replicate size (AC-02.22)

- Proportion `p̂` (extinction, fixation, threshold crossing): `SE = sqrt(p̂ (1 − p̂) / R)`.
- Mean: `SE = s / sqrt(R)`.
- Target half-width `ε` at 95% confidence: `R ≥ z² p(1 − p) / ε²` with `z = 1.96`. For `p = 0.5` and `ε = 0.01`, the standard gives `R ≥ 9,604`. Estimate `p` from a pilot run, or use `p = 0.5`.

### 2.8 Stationary versus transient (AC-02.23)

- Claim "stationary" only after a convergence diagnostic. Use total-variation distance `0.5 Σ|p − q|` between successive windows, below a declared threshold, or agreement across independent seeds.
- Report the burn-in length.
- Otherwise label the summary "transient" and give its time index.

### 2.9 Jensen gap (AC-02.24)

When a deterministic model stands in for a stochastic one, report `D_J = E[f(X)] − f(E[X])` for each QoI `f`, with MC SE. For convex `f`, `D_J ≥ 0`. Where Tier 0 curvature is available, the sign must agree with it.

## 3. Sensitivity and elasticity hierarchy (AC-02.25 to AC-02.29)

For input `θ` and QoI `y`, the elasticity is `ε_θ = (∂y/∂θ)(θ/y)`, dimensionless [-]. If `y = 0`, report the absolute sensitivity `∂y/∂θ` in QoI units per input unit, and say so. Second-order curvature γ is the second derivative used for Jensen's inequality.

Apply the tiers in order. Escalate only when the current tier's diagnostics fail.

### 3.1 Pre-screen check (Tier 3 trigger, AC-02.28)

Time one batch of 50 replicates and scale to 1,000. If the estimated time for the replicate count that Tier 1 or Tier 2 needs exceeds 600 s (10 min per 1,000 replicates), run Morris screening first (section 3.5). Otherwise go straight to Tier 0.

### 3.2 Tier 0: analytic or implicit function theorem (AC-02.25)

Use this when the QoI is an equilibrium `x*(θ)` that solves `F(x*, θ) = 0` with nonsingular `J_x`.

```python
dxdtheta = -np.linalg.solve(Jx, dFdtheta)   # dx*/dθ; solve, never invert
```

- Differentiate again for the second derivative.
- Compute elasticities and Jensen curvature γ this way when tractable.
- Cross-check against finite differences (section 1.5).
- Tier 0 must be attempted before any higher tier for an equilibrium QoI.

### 3.3 Tier 1: Monte Carlo with an interaction-capable metamodel (AC-02.26)

Default when Tier 0 is intractable:

1. Sample parameters from their declared distributions (Standard 03 provenance).
2. Evaluate the QoI on the sample.
3. Fit an interaction-capable metamodel: polynomial with interaction terms, GAM with tensor terms, or Gaussian process.
4. Derive sensitivities and elasticities from the metamodel.

Required diagnostics. Any failure escalates to Tier 2 and is logged.

- **Out-of-sample error.** Compute `Q² = 1 − PRESS / SS_tot` on a held-out sample of parameter draws. It must meet the threshold in the preregistered criteria (for example, C5). Report R² or Q² with its unit `[-]`.
- **Residuals.** No systematic pattern against fitted values, or a documented transformation.
- **Linearity.** If a linear summary is reported, its R² must be within a declared margin of the interaction metamodel's. Otherwise report only interaction-based indices.
- **Sample size.** At least 10 times the number of metamodel terms, or a justified GP length-scale fit.

A held-out sample of parameter draws is a verification check, not validation data. It does not turn calibration data into validation (Standard 01 AC-01.11).

### 3.4 Tier 2: Sobol' indices (AC-02.27)

Use when Tier 1 diagnostics fail. With `k` inputs, Saltelli sampling costs `N(k + 2)` evaluations. The SALib package provides `saltelli` sampling and `sobol` analysis with bootstrap confidence intervals. Pin it through `uv.lock`.

Checks, all within the bootstrap CI:

- `0 ≤ S_i ≤ S_Ti ≤ 1`.
- `Σ S_i ≤ 1`.
- If `S_Ti` is much larger than `S_i`, interactions are material and must be reported.

Sobol' indices are valid only for the QoI and the input distributions used.

### 3.5 Tier 3: Morris elementary effects pre-screen (AC-02.28)

Tier 3 is a pre-screen. It runs before Tiers 1 and 2 when the Section 3.1 trigger fires. It is not a fallback. Do not run it on a model cheap enough for Tier 1 directly.

- Use `r` trajectories, typically 10 to 50, costing `r(k + 1)` evaluations. SALib's Morris sampler and analyzer implement this.
- Report `μ*` (mean of absolute elementary effects) and `σ` for each input, in QoI units per input unit.
- Advance to Tiers 1 and 2 only inputs whose `μ*` exceeds the declared threshold.
- Hold screened-out inputs at nominal values and state that choice.
- A large `σ` relative to `μ*` indicates nonlinearity or interactions.

### 3.6 Escalation log (AC-02.29)

Keep one tracked log per analysis. Columns: `tier`, `qoi`, `reason`, `diagnostic`, `value`, `value_unit`, `threshold`, `result`. Every sensitivity index in a report carries its tier label.

## 4. Scope and reporting checks

- Replace every "globally unique" or "globally monostable" with the form in section 0.
- Every stochastic claim states `R`, the seed convention, the horizon, and the absorbed and censored counts (AC-02.31).
- Every metric mandated by `AGENTS.md` or by Standard 02 appears in the preregistered criteria (AC-02.12). Dropping one between versions is a deviation (AC-01.7).
- Do not write a number in prose that the suite did not produce (AC-01.5, guardrail 6).

## 5. Completion checklist

Record each row as `pass`, `fail`, or `not run`. Do not mark a check as passed unless its command printed the result.

| Area | Checks |
| :--- | :--- |
| ODE | 1.1 mass balance; 1.2 clamp audit; 1.3 guards; 1.4 tolerance sweep; 1.5 FD steps; 1.6 event location; 1.7 fixed point; 1.8 Floquet; 1.9 multistart; 1.10 canary; 1.11 suite table |
| Stochastic | 2.1 simplex and integers; 2.2 conservation; 2.3 deterministic limit; 2.4 analytic limits; 2.5 RNG streams; 2.6 absorption and censoring; 2.7 MC error; 2.8 stationarity; 2.9 Jensen gap |
| Sensitivity | 3.1 trigger; tier used and why (3.6 log) |

## 6. Known limits

- The code blocks are sketches for scipy, numpy, and SALib. Check them against the project's pinned versions before use.
- Standard 02 §3.3 has no in-repo incident for the stochastic checks. The first project to use them must exercise each one, and the standard stays draft until then.
- Metamodel choice (polynomial, GAM, or GP) is a modeling decision. Record it and its diagnostics. Do not pick the one that passes.
