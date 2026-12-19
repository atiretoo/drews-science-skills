# Antigravity adapter

Wires drews-science-skills into Antigravity as a plugin. Core content is linked from the repository root, never copied into this folder.

## What gets wired

| Link in the Antigravity destination | Points to |
| --- | --- |
| `rules/AGENTS.md` | repository `AGENTS.md` |
| `skills/` | repository `skills/` |
| `plugin.json` | `adapters/antigravity/plugin.json` |

Default destination: `~/.gemini/config/plugins/drews-science-skills` (on Windows, `%USERPROFILE%\.gemini\config\plugins\drews-science-skills`). Pass `-Dest` (PowerShell) or `--dest` (bash) to change it. Check that this matches the location your Antigravity build loads rules and plugins from.

## Setup

Preview first, then install:

```powershell
.\adapters\install.ps1 -Target antigravity -DryRun
.\adapters\install.ps1 -Target antigravity
```

```bash
bash adapters/install.sh --target antigravity --dry-run
bash adapters/install.sh --target antigravity
```

If Windows does not allow symbolic links, the installer tries a junction for folders and then falls back to copying. Copies do not update when the repository changes. Enable Developer Mode, or run elevated, and re-run the installer to get live links.

## Built-in science plugins and domain skills

- **Built-in science plugins** (chemistry, genomics, scientific literature, structural biology, science overview) are used as provided. The router refers to them by capability, not by file path.
- **Domain skills** (`tellurium`, `pkpd-modeling`, `sympy`, `uncertainty-and-units`) stay in your user-level skill location. Do not copy them into each project. Projects reference them by name when needed.

## Project repositories

Do not copy `.agents/` or other shared folders into a project. Give each project a short `AGENTS.md` that says to read the central router first. For projects that need the central files without copying them, use the project target:

```powershell
.\adapters\install.ps1 -Target project -Dest '<path-to-project-repo>'
```

This creates links under `.agents/` in that project. To keep them out of version control, add `.agents/` to the project's `.git/info/exclude`.

For the `CLAUDE.md` -> `AGENTS.md` pattern used by Claude Code, see [`../claude-code/README.md`](../claude-code/README.md).
