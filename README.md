# drews-science-skills

A vendor-neutral set of rules, standards, and agent skills for quantitative science done with AI agents. It covers mechanistic simulation, stochastic population and population-genetics models, PK/PD and physiological systems, and academic writing about them.

**Status:** `v0.1.0` core complete. Standards `01`–`07`, ADRs `0001`–`0006` (Accepted), 8 templates, 7 skills, and cross-platform freeze/narrative-extraction scripts + unit tests are in place.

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
├── AGENTS.md        # router (all agents)
├── README.md        # this file
├── standards/       # normative standards 01-07
├── decisions/       # MADR decision records (0000 template, 0001-0006 Accepted)
├── skills/          # 7 agentskills.io-format skills + Python helper scripts
├── templates/       # 8 starter templates (project AGENTS, YAML, prereg, card, atlas, contract, checklist)
├── tests/           # pytest unit tests for verify_freeze.py & extract_model_narrative.py
├── research/        # Phase 1-3 synthesis, gap analysis, and ODD-vs-Model-Card study
└── adapters/
    ├── install.ps1  # Windows PowerShell 5.1 installer
    ├── install.sh   # bash installer
    ├── antigravity/ # plugin.json, rules and skills wiring
    └── claude-code/ # CLAUDE.md -> AGENTS.md pattern, skills wiring
```

## Quick install

Run the installer with `-DryRun` (PowerShell) or `--dry-run` (bash) first to see what it would do. Nothing is changed in dry-run mode.

**Windows PowerShell 5.1:**

```powershell
.\adapters\install.ps1 -Target claude-code -DryRun
.\adapters\install.ps1 -Target claude-code
```

**bash:**

```bash
bash adapters/install.sh --target claude-code --dry-run
bash adapters/install.sh --target claude-code
```

| Target | What it wires | Default destination |
| --- | --- | --- |
| `antigravity` | `rules/AGENTS.md`, `skills/`, `plugin.json` | `~/.gemini/config/plugins/drews-science-skills` |
| `claude-code` | one link per skill | `~/.claude` (skills go to `skills/`) |
| `opencode` | `AGENTS.md` and one link per skill | `~/.config/opencode` |
| `project` | `.agents/drews-science-skills/AGENTS.md` and one link per skill | none; pass `-Dest` / `--dest` |

Use `-Mode copy` (PowerShell) or `--mode copy` (bash) if links are not possible. The installer falls back to copying automatically when Windows does not allow symbolic links, and says so in its output.

For a project repository:

```powershell
.\adapters\install.ps1 -Target project -Dest '<path-to-project-repo>'
```

Project repositories keep their own short `AGENTS.md`, which points to the central router. See the adapter READMEs for details:

- [`adapters/antigravity/README.md`](adapters/antigravity/README.md)
- [`adapters/claude-code/README.md`](adapters/claude-code/README.md)

## Roadmap

1. **Phases 1–3A (done):** project lessons synthesis, external standards gap analysis, ODD-vs-Model-Card study (`research/01`–`03`), `AGENTS.md` router, `adapters/`, `decisions/0000`–`0005`, and `standards/01`–`04`.
2. **Phases 3B–4 (done):** accepted ADR-0006 (Option C+ with boundary-function narrative extraction), `standards/05`–`07`, 8 `templates/`, 7 `skills/` with `verify_freeze.py` and `extract_model_narrative.py`, and `pytest` unit tests.
3. **Next (Pilot Migration):** pilot-test on `hpt-axis`, `t2d-ir`, and `cholesterol` (retiring duplicated `.agents/` copies via `adapters/install.ps1 -Target project`).

### Running the helper scripts and tests

```powershell
uv run --with pytest --with pyyaml pytest -v
uv run skills/mechanistic-prereg-and-freeze/scripts/verify_freeze.py --help
uv run skills/model-documentation-and-diagram-atlas/scripts/extract_model_narrative.py --help
```

## Privacy

This repository holds methods and public-domain references only. Do not add personal, clinical, or identifiable data, and do not add machine-specific paths. Keep private inputs in gitignored or encrypted locations.

## Acknowledgements

Built on ideas from the [K-Dense-AI](https://github.com/K-Dense-AI) `science-superpowers` and `scientific-agent-skills` projects, the agents.md and agentskills.io conventions, and published guidance on credible modeling and simulation (ASME V&V 40, Erdemir et al. 2020 "Ten Simple Rules", TRACE and ODD, MADR, Good Enough Practices, PEtab).
