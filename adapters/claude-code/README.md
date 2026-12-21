# Claude Code adapter

Claude Code reads `CLAUDE.md`, not `AGENTS.md`, and loads skills from `skills/` folders. This adapter wires the `v0.2.0` user-level `drews-science-skills` bundle without duplicating content into project repositories.

## 1. Install the user-level bundle (once)

```powershell
.\adapters\install.ps1 -Target claude-code -DryRun
.\adapters\install.ps1 -Target claude-code
```

```bash
bash adapters/install.sh --target claude-code --dry-run
bash adapters/install.sh --target claude-code
```

Under `~/.claude/` (on Windows, `%USERPROFILE%\.claude\`), the installer wires:

- `~/.claude/skills/<skill-name>` -> `skills/<skill-name>` (one link per skill; never overwrites an existing skill folder with the same name)
- `~/.claude/drews-science-skills/AGENTS.md` -> repository `AGENTS.md`
- `~/.claude/drews-science-skills/standards/` -> repository `standards/`
- `~/.claude/drews-science-skills/decisions/` -> repository `decisions/`
- `~/.claude/drews-science-skills/templates/` -> repository `templates/`

## 2. Install the `dss` CLI

Install the `dss` command globally in editable mode from the `drews-science-skills` repository root so every project uses the same verification, narrative-extraction, and symbol-export tooling (`dss export-symbols` from `model_doc.yaml`):

```bash
uv tool install -e .
```

## 3. Per project: `CLAUDE.md` -> `AGENTS.md`

Each project keeps one `AGENTS.md`, and `CLAUDE.md` points to it so Claude Code and other agents read the same rules.

```bash
ln -s AGENTS.md CLAUDE.md
```

```powershell
New-Item -ItemType SymbolicLink -Path CLAUDE.md -Target AGENTS.md
```

The PowerShell form needs Developer Mode or an elevated shell. If links are not possible, create `CLAUDE.md` with one line, `@AGENTS.md`, which Claude Code imports.

Project `AGENTS.md` files should stay to roughly 40–60 lines of project-specific rules and point to the user-level bundle (`~/.claude/drews-science-skills/AGENTS.md`) and `dss` CLI. `-Target project` (`--target project`) and `.git/info/exclude` wiring under `.agents/` were removed in `v0.2.0` (ADR-0007) because project-level links split from the central repository and are not recreated by a fresh clone. Follow Standard 08 for project repository layout (`docs/decisions/`, `scenarios/provenance/`, `scenarios/<scenario_id>/scenario.yaml`, `index.qmd`, and `_quarto.yml` with `embed-resources: true` and no `output-dir`).

## 4. Domain skills preflight and promotion

Keep domain and reporting skills (`tellurium`, `pkpd-modeling`, `pkpd-translation`, `sympy`, `uncertainty-and-units`, `quarto-authoring`, `bio-reporting-quarto-reports`, `statistical-reviewer`) in `~/.claude/skills/`, not in each project. Claude Code loads a skill when its description matches the task.

Before retiring a legacy project's `.agents/` folder, check user-level coverage against `adapters/domain-skills-manifest.yaml` and promote any missing `promote_to_user_level` skills (with matching `.licenses` entries):

```powershell
.\adapters\install.ps1 -Target claude-code -DryRun -CheckDomainSkills
.\adapters\install.ps1 -Target claude-code -PromoteDomainSkillsFrom '<path-to-legacy-project>'
```

```bash
bash adapters/install.sh --target claude-code --dry-run --check-domain-skills
bash adapters/install.sh --target claude-code --promote-domain-skills-from '<path-to-legacy-project>'
```

## Clean-up

Run domain-skill preflight/promotion first, then remove vendored `.agents/` copies from older projects. Do not copy `.agents/` into new projects or pass `-Target project`.
