# ADR-0001: Agent-agnostic repository and adapter architecture

## Metadata

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** 1 Scientist + Agents

## Context and Problem Statement

Three physiological modeling projects, `cholesterol`, `hpt-axis`, and `t2d-ir`, each started from the same copied `.agents/` scaffold and `AGENTS.md`. Across those three repositories there are 157 unique tracked paths under `.agents/` plus `AGENTS.md`. Of these, 156 of 157 are byte-for-byte identical in all three repos. Only `AGENTS.md` diverged (`cholesterol` 2,189 B, `hpt-axis` 2,564 B, `t2d-ir` 2,751 B). Copy-paste governance therefore spreads every defect to every repo. The clearest example: `model-release-checklist.md` requires `src/config/model_symbols.csv` as a single source of truth. That rule was introduced in `cholesterol` at `40a4f49`, but the file there is still a 55-byte header-only stub, while `hpt-axis` has 102 rows and `t2d-ir` has 144 rows.

The question is how to hold shared methodology in one place, readable by any coding agent, without tying it to one vendor's tool layout.

## Decision Drivers

- One source of truth for shared rules and skills; a fix should land once.
- Vendor neutrality: the same content must work in Antigravity, OpenCode, Claude Code, and Cursor.
- Operating model is 1 Scientist + Agents. Any second human reviewer is optional and must never gate a merge or release.
- Low maintenance: the project repos should stay lean.
- Cross-platform operation. `prereg.sh` required Git Bash path normalization (`a9ebfbc`), and bash-only helpers fail under Windows PowerShell 5.1.

## Considered Options

- **A. Status quo:** keep vendored per-repo `.agents/` copies and a bespoke `AGENTS.md` in each repo.
- **B. Tool-specific central repo:** one shared folder, but laid out for a single agent product (for example, only Antigravity's config layout).
- **C. Open core plus thin adapters:** a vendor-neutral root built on the open `agents.md` convention and the `agentskills.io` skill format, with tool wiring isolated in `adapters/`.
- **D. Git submodule or subtree of the whole `.agents/` tree:** share the copy by mounting it, with no adapter layer.

## Decision Outcome

Chosen option: "C. Open core plus thin adapters", because it is the only option that removes the 156/157 duplication, stays vendor-neutral, and keeps the content free of tool-specific structure. Option D shares the bytes but still ties every repo to one checkout layout and carries the tool wiring into every project. Option B repeats the single-vendor lock-in that the copies already have.

The central repository layout is:

- `AGENTS.md` at the root: an open router, under 150 lines, that points to `standards/`, `decisions/`, `skills/`, and `templates/`.
- `adapters/`: thin wrappers only (for example `adapters/antigravity/`, `adapters/claude-code/`, plus `install.ps1` and `install.sh`). Adapters hold no methodology text, only the wiring needed to register `skills/` and `AGENTS.md` with a tool.
- Each project repo (`cholesterol`, `hpt-axis`, `t2d-ir`, and future population or population-genetics repos) keeps a project-specific `AGENTS.md` of about 40 to 60 lines and mounts the central repo through an adapter.

### Consequences

- Positive: The 156 of 157 byte-identical `.agents/` and `AGENTS.md` paths are replaced by one central source. A fix made once reaches every project.
- Positive: Adding a new coding agent means writing one adapter, not editing the methodology.
- Positive: The project repos become small, which makes their own science easier to review.
- Negative: Each project needs an install or mount step. Adapters must be kept in sync with the agent tools they wrap.
- Negative: On Windows, symlinks may need elevated rights or developer mode. The install helper should fall back to copying or junctions, and this must be tested under PowerShell.
- Negative: Projects are coupled to a central version. Pinning a version per project is required so that a central change does not silently alter a frozen confirmatory analysis (see ADR-0004).

## Evidence and Links

- `research/01-project-lessons-synthesis.md` §1 (The Cost of Copy-Paste Governance) and §4 (Inventory of `.agents/` Skills & Rules).
- `research/02-external-standards-and-gap-analysis.md` §3 (Agent-Agnostic Repository Architecture Proposal) and §5 (Decisions Locked In).
- `cholesterol` commit `40a4f49` (origin of the `model_symbols.csv` rule) and the header-only `src/config/model_symbols.csv`.
- `hpt-axis` and `t2d-ir` `src/config/model_symbols.csv` (102 and 144 rows).
- `hpt-axis` and `cholesterol` helper scripts `prereg.sh`; commit `a9ebfbc` in `hpt-axis`.
- Related: ADR-0002 (layer separation), ADR-0003 (workflow and domain skills), ADR-0004 (freeze and pinning rules).
