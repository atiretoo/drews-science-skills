# TRACE Model Card: `<model-id>` v`<X.Y.Z>`

One page. Fill every field from generated sources (`model_doc.yaml`, the scenario file, the provenance ledger, or a results CSV). Do not type numbers into this card.

| Field | Value |
| :--- | :--- |
| Model ID and version | `<model-id>` / `<X.Y.Z>` |
| Model family | `<continuous-ode \| discrete-time-stochastic \| hybrid>` |
| Equilibrium or regime type | `<fixed_point \| periodic_orbit(T = <value> <unit>) \| stochastic_stationary \| stochastic_transient \| none>` |
| Latest freeze tag and code SHA | `<tag>` / `<git SHA, 40 hex>` (or `none`: Mode 1 only) |
| Latest result label | `<exploratory \| exploratory-remediation \| confirmatory-stage1 \| confirmatory-fresh-data>` |

## 1. Context of Use

- Question: `<question>`
- Intended use: `<decision or inference>`
- Not intended for: `<out_of_scope_uses>`
- Quantities of interest [units]: `<QoI [unit]>`
- Risk tier: `<1 | 2 | 3>`

## 2. Model Structure

- States: `<n_states>` [-], from `model_doc.yaml`
- Inputs: `<n_inputs>` [-]. Parameters: `<n_parameters>` [-]
- Scheduling: `<none (continuous-ode) \| n steps in schedule_order>`
- Code reference: `<tag>:<path>` (Standard 04 AC-04.13)

## 3. Data Pedigree

| Dataset ID | Role | SHA-256 (first 12 hex) | Status |
| :--- | :--- | :--- | :--- |
| `<ds_id>` | `<calibration \| validation \| reserved>` | `<12 hex>` | `<available \| consumed \| retired>` |

Parameter provenance, counts by status from `provenance/parameters.yaml`: `verified` `<n>` [-], `unverified_local` `<n>` [-], `calibrated` `<n>` [-], `assumed` `<n>` [-].

## 4. Verification and Validation Summary

| Check | Standard | Result | Label |
| :--- | :--- | :--- | :--- |
| Verification suite | 02 AC-02.14 | `<pass/fail, n/N>` | `<label>` |
| Tolerance sweep, change between two tightest `rtol` | 02 AC-02.4 | `<value> <unit>` | `<label>` |
| Parity canary | 02 AC-02.13 | `<pass/fail, tolerance>` | `<label>` |
| Analytic special cases | 02 AC-02.19 | `<pass/fail, n/N>` | `<label>` |
| Sensitivity tier used | 02 AC-02.29 | `<tier and reason>` | `<label>` |
| Calibration fit (in-sample) | 01 AC-01.12 | `<metric, dataset ID>` | in-sample calibration, not validation |
| Held-out validation | 01 AC-01.8 | `<metric, dataset ID>` or `none` | `<label>` or `not performed` |
| Stage-1 verdict | 01 AC-01.6 | `<passed/total>` | `confirmatory-stage1` |

If no held-out dataset exists, the validation row says so. Calibration results are never presented as validation.

## 5. Warning Placard: Valid Domain and Caveats

Copied from the `caveats` block of `model_doc.yaml`.

- Valid domain [units]: `<state, parameter, and input bounds>`
- Extrapolation policy: `<error | clamp_with_flag>`. Flag count reported: `<n>` [-]
- Unverified or assumed parameters (Standard 03 AC-03.10): `<symbols>`
- Scope language: `<no multistability observed across N = <int> starts and continuation over [<a>, <b>] (<units>)>`
- Discretization or normalization sensitivity: `<statement>`
- Not validated for: `<list>`

## 6. Links

- Atlas (render locally): `diagram-atlas.qmd`
- Model documentation: `model_doc.yaml`
- Scenario file: `<scenarios/<scenario_id>.yaml>`
- Preregistration and freeze manifest: `<preregistration path>`, `<freezes/<version>.yaml>`
- Red-team report: `<path>`
- Code: repository tag `<vX.Y.Z>`
