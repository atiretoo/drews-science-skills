# ADR-0007: User-level bundles, CLI packaging, symbol registry consolidation, and project layout

## Metadata

- **Status:** Accepted
- **Date:** 2026-12-21
- **Deciders:** 1 Scientist + Agents
- **Supersedes:** Project-wiring clause of ADR-0001 (`-Target project` and `.git/info/exclude`); transitional `model_symbols.csv` registry retention in ADR-0005

## Context and Problem Statement

Pilot planning against `hpt-axis`, `t2d-ir`, and `cholesterol` exposed three structural gaps in the `v0.1.0` central-repository design:

1. **Project-level `.agents/` links caused split-brain configuration and broke fresh clones.** Wiring central files into `<project>/.agents/` via `-Target project` and hiding them with `.git/info/exclude` (ADR-0001) meant every fresh `git clone` started with a broken or missing `.agents/` tree until an installer ran manually, while older vendored `.agents/` folders coexisted with user-level skills and diverged silently.
2. **Bundling only `AGENTS.md` and `skills/` left `standards/`, `decisions/`, and `templates/` unreachable from project repositories.** Once project-level `.agents/` wiring is removed, agents working inside an independent science repo still need reliable read access to the normative standards, ADRs, and templates, plus an executable CLI (`dss`) that does not rely on fragile relative paths back to the central repo checkout.
3. **Legacy domain skills and dual symbol registries blocked clean migration.** Legacy `.agents/skills/` folders held both the 15 `science-superpowers` workflow skills (replaced by `skills/` under ADR-0003) and actively used domain/tooling skills (`tellurium`, `pkpd-modeling`, `pkpd-translation`, `sympy`, `uncertainty-and-units`, `quarto-authoring`, `bio-reporting-quarto-reports`, `statistical-reviewer`). Retiring `.agents/` without first promoting those skills to user level would break project runs. Meanwhile, keeping `model_symbols.csv` as an independent registry alongside `model_doc.yaml` (ADR-0005 vs. ADR-0006) recreated the same manual sync drift seen in Phase 1. Finally, science project repositories lacked a uniform, project-independent layout for decisions, Quarto HTML rendering, and scenarios.

## Decision Drivers

- Fresh clones of any science project repository must work immediately without hidden `.git/info/exclude` links or vendored `.agents/` copies.
- User-level agent installations must expose the full `drews-science-skills` methodology bundle (`AGENTS.md`, `skills/`, `standards/`, `decisions/`, `templates/`) without duplicating files into project repos.
- Verification, narrative extraction, and symbol export tooling must run through a versioned, cross-platform CLI (`dss`) installed globally via `uv tool`.
- Legacy `.agents/` folders must not be removed until required domain skills and licenses are verified or promoted to user level.
- One authoritative machine-readable file (`model_doc.yaml`) must own the symbol registry, eliminating dual-registry drift.
- Project repositories need a consistent, portable layout for project decisions, self-contained Quarto reports, and scenarios that never collides with the central methodology repo.

## Considered Options

- **A. Keep `-Target project` with `.git/info/exclude`:** retain per-project `.agents/` links and extend them to link `standards/`, `decisions/`, and `templates/`.
- **B. Vendor a pinned subtree into every project:** copy or git-subtree the central repo and helper scripts into each science project.
- **C. User-level bundles + `dss` CLI package + manifest-gated domain promotion + `model_doc.yaml` authority + Standard 08 project layout:** remove `-Target project`, link the full methodology bundle at user level, package `dss` via `pyproject.toml` and `uv tool`, gate `.agents/` retirement on `adapters/domain-skills-manifest.yaml`, generate `model_symbols.csv` from `model_doc.yaml`, and standardize project repositories under Standard 08.

## Decision Outcome

Chosen option: "C. User-level bundles + `dss` CLI package + manifest-gated domain promotion + `model_doc.yaml` authority + Standard 08 project layout", because it eliminates split-brain `.agents/` state and broken clones (which Option A keeps), avoids re-introducing copy-paste governance (Option B), and aligns tool wiring, CLI execution, symbol provenance, and project structure into one coherent `v0.2.0` contract.

The decision has six parts:

1. **Deprecate `-Target project` and `.git/info/exclude` wiring (superseding the project-wiring clause of ADR-0001).** `adapters/install.ps1` and `adapters/install.sh` remove the `project` target in `v0.2.0` (exiting non-zero with migration guidance when passed). Project repositories no longer mount `.agents/drews-science-skills/` or add `.agents/` entries to `.git/info/exclude`.
2. **Bundle `standards/`, `decisions/`, and `templates/` alongside `AGENTS.md` and `skills/` in user-level installs.** Each user-level adapter links the complete methodology bundle from the central repository:
   - `antigravity` (`~/.gemini/config/plugins/drews-science-skills/`): `rules/AGENTS.md`, `skills/`, `standards/`, `decisions/`, `templates/`, and `plugin.json` (`v0.2.0`).
   - `claude-code` (`~/.claude/`): individual links under `skills/<skill-name>` plus `drews-science-skills/{AGENTS.md,standards,decisions,templates}`.
   - `opencode` (`${XDG_CONFIG_HOME:-$HOME/.config}/opencode/`): `AGENTS.md`, individual links under `skills/<skill-name>`, plus `drews-science-skills/{AGENTS.md,standards,decisions,templates}`.
3. **Package the `dss` CLI via `pyproject.toml` and `uv tool`.** Tooling scripts (`verify_freeze.py`, `extract_model_narrative.py`, and symbol export) are exposed through an installable Python package (`pyproject.toml`, `dss` entry point) installed at user level with `uv tool install -e .` from the central repository root.
4. **Preflight and promote domain skills before retiring legacy `.agents/`.** `adapters/domain-skills-manifest.yaml` partitions legacy `.agents/skills/` entries into `replaced_by_dss` (the 15 `science-superpowers` workflow skills), `promote_to_user_level` (8 actively used domain and reporting skills), `optional_specialty` (3 unused specialty skills), and `undecided` (1 deferred item). Installers provide `-CheckDomainSkills` / `--check-domain-skills` and `-PromoteDomainSkillsFrom` / `--promote-domain-skills-from` to copy missing `promote_to_user_level` skills and matching `.licenses` entries into the tool's user-level skills directory (`~/.gemini/config/skills` for Antigravity; `<dest>/skills` for Claude Code and OpenCode) before deleting `.agents/`.
5. **Make `model_doc.yaml` the single authoritative symbol registry.** Superseding the transitional retention of `model_symbols.csv` in ADR-0005, `model_doc.yaml` (ADR-0006, Standard 05) is the sole source of truth for states, parameters, and inputs. Tabular CSV views are generated on demand via `dss export-symbols` rather than edited or maintained separately.
6. **Adopt Standard 08 for project-independent science repository layout.** Every science project repository uses a uniform, standalone structure:
   - `docs/decisions/` for project-specific MADRs (keeping project decisions distinct from central `decisions/`).
   - In-place Quarto HTML rendering alongside `.qmd` sources via `_quarto.yml` without `output-dir` and with `embed-resources: true` (keeping generated HTML untracked per `AGENTS.md` guardrail 12 while producing portable, self-contained HTML without `_output/` asset trees).
   - A root `index.qmd` rendered to `index.html` serving as the project browser.
   - A unified scenario tree using `scenarios/provenance/` and `scenarios/<scenario_id>/scenario.yaml`.

### Consequences

- Positive: Fresh clones of project repositories never fail due to missing `.agents/` symlinks or uninitialized `.git/info/exclude` rules.
- Positive: Every agent tool receives the same live user-level `standards/`, `decisions/`, `templates/`, `skills/`, and `AGENTS.md`, plus a single `dss` command on `PATH`.
- Positive: Manifest-gated promotion (`adapters/domain-skills-manifest.yaml`) prevents accidental loss of domain skills or `.licenses` provenance when cleaning up legacy `.agents/` folders.
- Positive: Generating CSV views via `dss export-symbols` from `model_doc.yaml` removes the last dual-maintenance path between symbol tables and model documentation.
- Positive: Standard 08 gives every modeling project predictable paths for project MADRs, scenario configs, provenance, and self-contained Quarto HTML artifacts.
- Negative: Contributors must run both the user-level adapter installer and `uv tool install -e .` once per machine when setting up a workstation. Mitigation: both steps are idempotent, documented in the adapter READMEs, and verified with `--dry-run` / `-DryRun`.
- Negative: Removing `-Target project` breaks any existing project hook or script that hardcoded `.agents/drews-science-skills/`. Mitigation: `install.ps1` and `install.sh` fail loudly with explicit migration instructions when `project` is passed.
- Negative: `setting-up-reproducible-analysis` remains in `undecided` inside `adapters/domain-skills-manifest.yaml` and requires a follow-up decision before retirement or promotion.

## Evidence and Links

- `adapters/install.ps1`, `adapters/install.sh`, `adapters/antigravity/plugin.json` (`0.2.0`), and `adapters/domain-skills-manifest.yaml`.
- `adapters/antigravity/README.md` and `adapters/claude-code/README.md`.
- `decisions/0001-agent-agnostic-repo-and-adapter-architecture.md` (project-wiring clause superseded here).
- `decisions/0003-replace-workflow-keep-domain-skills.md` (15 `science-superpowers` skills replaced; domain skill inventory).
- `decisions/0005-yaml-scenarios-hashed-csvs-and-provenance.md` (transitional `model_symbols.csv` retention superseded here).
- `decisions/0006-model-documentation-human-vs-machine-readability.md` (`model_doc.yaml` specification).
- `research/01-project-lessons-synthesis.md` §4 (legacy `.agents/skills` inventory).
