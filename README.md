# drews-science-skills

A vendor-neutral set of rules, standards, and agent skills for quantitative science done with AI agents. It covers mechanistic simulation, stochastic population and population-genetics models, PK/PD and physiological systems, and academic writing about them.

**Status:** `v0.2.0` released. Standards `01`–`08`, ADRs `0001`–`0007` (Accepted), 11 templates, 8 skills, and the installable `dss` Python CLI + unit tests (`95 passed`) are in place.

## Why this exists

Several physiology modeling projects each copied the same agent workflow folder by hand. Over time the copies drifted apart, and the lessons learned in one project did not reach the others. The same problems came up repeatedly:

- Remediation runs were evaluated on the same data that exposed the failure, then reported as confirmatory results.
- Parameters tuned on a dataset were reported as validated against that same dataset.
- Parameter values drifted between plans, preregistrations, code, and manuscripts.
- Code changed after a verdict was frozen, and the freeze check did not notice.

This repository keeps one copy of the rules, written so that agents and humans can follow them, and so that each rule can be checked.

## How it works

The design follows the open [agents.md](https://agents.md) convention and the [agentskills.io](https://agentskills.io) skill format. Everything core is plain Markdown, YAML, Python, or Quarto. Tool-specific wiring lives in `adapters/` and never duplicates core content.

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Short router. Any agent that reads `AGENTS.md` starts here. |
| `standards/` | Normative rules: what must be true, and why. |
| `decisions/` | Short, immutable records (MADR format) of settled choices. |
| `skills/` | Runbooks, one folder per skill, each with a `SKILL.md`. |
| `templates/` | Starter files: project `AGENTS.md`, scenario YAML, preregistration, model card, atlas, and more. |
| `adapters/` | Thin wrappers and install scripts for specific tools. |
| `research/` | The evidence behind the design. |

### Operating model

**1 Scientist + Agents.** The scientist owns the question, the domain assumptions, and the final sign-off. Agents do the framing, building, verification, red-team review, and documentation. A second human reviewer is welcome when available but is never a required gate.

### Two modes of work

- **Mode 1 (Exploratory / Construction):** build and debug models freely, with the scope logged. Results are hypotheses.
- **Mode 2 (Confirmatory):** a frozen code commit, one YAML file per scenario, fixed random seeds, and SHA-256 hashes for every data file. Calibration and validation are kept separate.

## Domain scope

- **Continuous-time ODE models**, including equilibria, periodic orbits, Jacobian and Floquet analysis, and multistart checks.
- **Discrete-time stochastic population and population-genetics models**, including Hardy-Weinberg and Wright-Fisher checks, extinction and fixation probabilities, and replicate sizing.
- **PK/PD and physiological systems**, including cross-model coupling contracts and unit discipline.
- **Academic writing** for model-based papers, including numbers generated from results, symbol definitions, and citation checks.

## Repository layout

```text
drews-science-skills/
├── AGENTS.md        # router (all agents; paths relative to bundle root)
├── README.md        # this file
├── pyproject.toml   # Python package & `dss` CLI entry points
├── src/             # `drews_science_skills` package (`cli`, `verify_freeze`, `extract_model_narrative`, `symbols`, `domain_skills`)
├── standards/       # normative standards 01-08
├── decisions/       # MADR decision records (0000 template, 0001-0007 Accepted)
├── skills/          # 8 agentskills.io-format skills + thin PEP-723 shims
├── templates/       # 11 starter templates (project AGENTS, index.qmd, _quarto.yml, .gitignore, YAML, prereg, card, atlas, contract, checklist)
├── tests/           # pytest unit tests for `dss` CLI, freeze verifier, narrative extractor & symbols
├── research/        # Phase 1-3 synthesis, gap analysis, and ODD-vs-Model-Card study
└── adapters/
    ├── install.ps1  # Windows PowerShell 5.1 user-level installer + domain-skill promoter
    ├── install.sh   # bash user-level installer + domain-skill promoter
    ├── domain-skills-manifest.yaml
    ├── antigravity/ # plugin.json, user-level setup guide
    └── claude-code/ # CLAUDE.md -> AGENTS.md pattern, user-level setup guide
```

## Quick install

1. Install the `dss` CLI globally with `uv` (or run directly via `uvx --from git+https://github.com/<owner>/drews-science-skills@v0.2.0 dss ...` in fresh clones/CI):

```powershell
uv tool install --force -e .
dss --version
```

2. Install the user-level agent bundle (`AGENTS.md`, `skills/`, `standards/`, `decisions/`, `templates/`) using `-DryRun` (PowerShell) or `--dry-run` (bash) first:

**Windows PowerShell 5.1:**

```powershell
.\adapters\install.ps1 -Target antigravity -DryRun
.\adapters\install.ps1 -Target antigravity -PromoteDomainSkillsFrom '<path-to-legacy-repo>'
```

**bash:**

```bash
bash adapters/install.sh --target claude-code --dry-run
bash adapters/install.sh --target claude-code --promote-domain-skills-from '<path-to-legacy-repo>'
```

| Target | What it wires | Default destination |
| --- | --- | --- |
| `antigravity` | `rules/AGENTS.md`, `skills/`, `standards/`, `decisions/`, `templates/`, `plugin.json` | `~/.gemini/config/plugins/drews-science-skills` |
| `claude-code` | one link per skill in `skills/` + `drews-science-skills/` bundle | `~/.claude` |
| `opencode` | `AGENTS.md`, one link per skill in `skills/` + `drews-science-skills/` bundle | `~/.config/opencode` |

Use `-Mode copy` (PowerShell) or `--mode copy` (bash) if links are not possible. The installer automatically refreshes fallback copies on re-run. `-Target project` is deprecated (ADR-0007); science repositories keep only a lean `AGENTS.md` and `model_doc.yaml` without `.agents/` wiring (Standard 08). See:

- [`adapters/antigravity/README.md`](adapters/antigravity/README.md)
- [`adapters/claude-code/README.md`](adapters/claude-code/README.md)

## Roadmap

1. **Phases 1–4 (`v0.1.0`, done):** project lessons synthesis, gap analysis, ODD-vs-Model-Card study (`research/01`–`03`), `AGENTS.md`, `decisions/0000`–`0006`, `standards/01`–`07`, `templates/`, `skills/`, and unit tests.
2. **Pilot Hardening (`v0.2.0`, done):** `dss` CLI packaging, user-level bundle completeness (`standards/`, `decisions/`, `templates/`), domain-skill promotion, `model_doc.yaml` primary symbol registry with mandatory `@modelRole`/`model_role:` tags, and Standard 08 repository layout (`docs/decisions/`, in-place HTML with root `index.qmd`, `scenarios/provenance/` + `scenarios/<id>/`).

### Running the `dss` CLI and tests

```powershell
uv run --with pytest --with pyyaml pytest -v
dss verify-freeze --help
dss extract-narrative --help
dss check-symbols --help
dss export-symbols --help
dss check-domain-skills --help
```

## Privacy

This repository holds methods and public-domain references only. Do not add personal, clinical, or identifiable data, and do not add machine-specific paths. Keep private inputs in gitignored or encrypted locations.

## Acknowledgements

Built on ideas from the [K-Dense-AI](https://github.com/K-Dense-AI) `science-superpowers` and `scientific-agent-skills` projects, the agents.md and agentskills.io conventions, and published guidance on credible modeling and simulation (ASME V&V 40, Erdemir et al. 2020 "Ten Simple Rules", TRACE and ODD, MADR, Good Enough Practices, PEtab).
