# Claude Code adapter

Claude Code reads `CLAUDE.md`, not `AGENTS.md`, and loads skills from `skills/` folders. This adapter bridges the two without duplicating content.

## 1. Install the skills (user level, once)

```powershell
.\adapters\install.ps1 -Target claude-code -DryRun
.\adapters\install.ps1 -Target claude-code
```

```bash
bash adapters/install.sh --target claude-code --dry-run
bash adapters/install.sh --target claude-code
```

The installer adds one link per skill under `~/.claude/skills/` (on Windows, `%USERPROFILE%\.claude\skills\`). It never overwrites an existing skill folder with the same name.

## 2. Per project: `CLAUDE.md` -> `AGENTS.md`

Each project keeps one `AGENTS.md`, and `CLAUDE.md` points to it so Claude Code and other agents read the same rules.

```bash
ln -s AGENTS.md CLAUDE.md
```

```powershell
New-Item -ItemType SymbolicLink -Path CLAUDE.md -Target AGENTS.md
```

The PowerShell form needs Developer Mode or an elevated shell. If links are not possible, create `CLAUDE.md` with one line, `@AGENTS.md`, which Claude Code imports.

Project `AGENTS.md` files should include a pointer to the central router, for example: "Read the central router first: `.agents/drews-science-skills/AGENTS.md` (created by the project target of `install`)." Keep the project file to roughly 40-60 lines of project-specific rules.

To link the central router into a project:

```powershell
.\adapters\install.ps1 -Target project -Dest '<path-to-project-repo>'
```

## 3. Domain skills on demand

Keep these in your user-level skills folder (`~/.claude/skills/`), not in each project:

- `tellurium`, `pkpd-modeling`, `sympy`, `uncertainty-and-units` (from the K-Dense `scientific-agent-skills` set)
- any science plugins your Claude Code install provides

Claude Code loads a skill when its description matches the task, so these stay available without adding files to each repository.

## Clean-up

Remove vendored `.agents/` copies from older projects once the central router and skills cover their needs. Do not copy `.agents/` into new projects.
