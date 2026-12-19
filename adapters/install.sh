#!/usr/bin/env bash
# Wires drews-science-skills into an agent tool or a project. Core files are linked, not duplicated.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: adapters/install.sh --target <antigravity|claude-code|opencode|project> [options]

Options:
  --target <name>      antigravity, claude-code, opencode, or project (required)
  --dest <path>        Destination root. Defaults per tool. Required for project (the project directory).
  --mode <link|copy>   link (default): symbolic links. copy: duplicate files.
  --dry-run            Print the planned actions without changing anything.
  -h, --help           Show this help.
EOF
}

TARGET=""
DEST=""
MODE="link"
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="${2:-}"; shift 2 ;;
    --dest) DEST="${2:-}"; shift 2 ;;
    --mode) MODE="${2:-}"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

case "$TARGET" in
  antigravity|claude-code|opencode|project) ;;
  *) echo "Error: --target must be one of: antigravity, claude-code, opencode, project" >&2; exit 2 ;;
esac

case "$MODE" in
  link|copy) ;;
  *) echo "Error: --mode must be link or copy" >&2; exit 2 ;;
esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
CORE_AGENTS="$REPO_ROOT/AGENTS.md"
CORE_SKILLS="$REPO_ROOT/skills"
ANTIGRAVITY_PLUGIN="$SCRIPT_DIR/antigravity/plugin.json"

case "$TARGET" in
  antigravity) default_dest="$HOME/.gemini/config/plugins/drews-science-skills" ;;
  claude-code) default_dest="$HOME/.claude" ;;
  opencode) default_dest="${XDG_CONFIG_HOME:-$HOME/.config}/opencode" ;;
  project) default_dest="" ;;
esac

[ -n "$DEST" ] || DEST="$default_dest"
if [ -z "$DEST" ]; then
  echo "Error: --dest is required for --target project (path to the project repository)" >&2
  exit 2
fi
case "$DEST" in
  /*) ;;
  *) DEST="$PWD/$DEST" ;;
esac
if [ "$TARGET" = "project" ] && [ ! -d "$DEST" ]; then
  echo "Error: project directory not found: $DEST" >&2
  exit 2
fi

link_entry() {
  local link="$1" src="$2" src_abs
  if [ ! -e "$src" ]; then
    echo "[skip] source does not exist yet: $src"
    return 0
  fi
  src_abs="$(cd "$(dirname "$src")" && pwd)/$(basename "$src")"

  if [ -L "$link" ]; then
    if [ "$(readlink -f "$link")" = "$(readlink -f "$src_abs")" ]; then
      echo "[ok]   already linked: $link"
    else
      echo "[warn] $link points to a different target; left unchanged"
    fi
    return 0
  fi
  if [ -e "$link" ]; then
    echo "[warn] $link already exists and is not a link; left unchanged"
    return 0
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] $MODE : $link -> $src_abs"
    return 0
  fi

  mkdir -p "$(dirname "$link")"
  if [ "$MODE" = "link" ]; then
    ln -s "$src_abs" "$link"
    echo "[link] $link -> $src_abs"
  else
    cp -R "$src_abs" "$link"
    echo "[copy] $link (a copy does not follow later source changes; delete it and re-run to refresh)"
  fi
}

link_skills() {
  local base="$1" d name found=0
  for d in "$CORE_SKILLS"/*/; do
    [ -f "$d/SKILL.md" ] || continue
    found=1
    name="$(basename "$d")"
    link_entry "$base/$name" "${d%/}"
  done
  if [ "$found" -eq 0 ]; then
    echo "[skip] no skills (folders containing SKILL.md) found under $CORE_SKILLS"
  fi
}

echo "Target: $TARGET | Mode: $MODE | Dest: $DEST | DryRun: $DRY_RUN"

case "$TARGET" in
  antigravity)
    link_entry "$DEST/rules/AGENTS.md" "$CORE_AGENTS"
    link_entry "$DEST/skills" "$CORE_SKILLS"
    link_entry "$DEST/plugin.json" "$ANTIGRAVITY_PLUGIN"
    ;;
  claude-code)
    link_skills "$DEST/skills"
    ;;
  opencode)
    link_entry "$DEST/AGENTS.md" "$CORE_AGENTS"
    link_skills "$DEST/skills"
    ;;
  project)
    link_entry "$DEST/.agents/drews-science-skills/AGENTS.md" "$CORE_AGENTS"
    link_skills "$DEST/.agents/skills"
    if [ "$DRY_RUN" -eq 0 ]; then
      echo "Note: links under .agents/ are local wiring. Add .agents/ to .git/info/exclude to keep them untracked."
    fi
    ;;
esac

echo "Done."
