# Antigravity adapter

Wires `drews-science-skills` (`v0.2.0`) into Antigravity as a user-level plugin bundle. Core content is linked from the repository root, never copied into this folder or into project repositories.

## What gets wired

| Link in the Antigravity destination | Points to |
| --- | --- |
| `rules/AGENTS.md` | repository `AGENTS.md` |
| `skills/` | repository `skills/` |
| `standards/` | repository `standards/` |
| `decisions/` | repository `decisions/` |
| `templates/` | repository `templates/` |
| `plugin.json` | `adapters/antigravity/plugin.json` |

Default destination: `~/.gemini/config/plugins/drews-science-skills` (on Windows, `%USERPROFILE%\.gemini\config\plugins\drews-science-skills`). Pass `-Dest` (PowerShell) or `--dest` (bash) to change it. Check that this matches the location your Antigravity build loads rules and plugins from.

## Setup

Preview first, then install the user-level bundle:

```powershell
.\adapters\install.ps1 -Target antigravity -DryRun
.\adapters\install.ps1 -Target antigravity
```

```bash
bash adapters/install.sh --target antigravity --dry-run
bash adapters/install.sh --target antigravity
```

If Windows does not allow symbolic links, the installer tries a junction for folders and then falls back to copying. Copies do not update when the repository changes. Enable Developer Mode, or run elevated, and re-run the installer to get live links.

## Install the `dss` CLI

Install the `dss` command globally in editable mode from the `drews-science-skills` repository root so every project uses the same verification, narrative-extraction, and symbol-export tooling (`dss export-symbols` from `model_doc.yaml`):

```bash
uv tool install -e .
```

## Built-in science plugins and domain skills

- **Built-in science plugins** (chemistry, genomics, scientific literature, structural biology, science overview) are used as provided. The router refers to them by capability, not by file path.
- **User-level domain skills** (`tellurium`, `pkpd-modeling`, `pkpd-translation`, `sympy`, `uncertainty-and-units`, `quarto-authoring`, `bio-reporting-quarto-reports`, `statistical-reviewer`) live in `~/.gemini/config/skills` (on Windows, `%USERPROFILE%\.gemini\config\skills`), separate from the plugin folder. Do not copy them into project repositories.

Before retiring a legacy project's `.agents/` folder, check user-level domain-skill coverage and promote any missing `promote_to_user_level` skills (and their matching `.licenses` entries) listed in `adapters/domain-skills-manifest.yaml`:

```powershell
.\adapters\install.ps1 -Target antigravity -DryRun -CheckDomainSkills
.\adapters\install.ps1 -Target antigravity -PromoteDomainSkillsFrom '<path-to-legacy-project>'
```

```bash
bash adapters/install.sh --target antigravity --dry-run --check-domain-skills
bash adapters/install.sh --target antigravity --promote-domain-skills-from '<path-to-legacy-project>'
```

## Project repositories

`-Target project` (`--target project`) and `.git/info/exclude` wiring under `.agents/` were removed in `v0.2.0` (ADR-0007). Project-level links split from the central repository and are not recreated by a fresh clone.

Instead, keep each science project repository self-contained:

- Give the project a short `AGENTS.md` (roughly 40–60 lines) that points to the user-level `drews-science-skills` bundle and `dss` CLI.
- Follow the Standard 08 project layout (`docs/decisions/` for project MADRs, `scenarios/provenance/`, `scenarios/<scenario_id>/scenario.yaml`, `index.qmd`, and `_quarto.yml` with `embed-resources: true` and no `output-dir`).
- Promote domain skills from any legacy `.agents/skills/` folder first, then remove `.agents/` from the project.

For the `CLAUDE.md` -> `AGENTS.md` pattern used by Claude Code, see [`../claude-code/README.md`](../claude-code/README.md).
