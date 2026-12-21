#!/usr/bin/env bash
# Wires drews-science-skills into a user-level agent tool. Core files are linked, not duplicated.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: adapters/install.sh --target <antigravity|claude-code|opencode> [options]

Options:
  --target <name>                   antigravity, claude-code, or opencode (required).
                                    The project target was removed in v0.2.0 (ADR-0007).
  --dest <path>                     Destination root. Defaults per tool.
  --mode <link|copy>                link (default): symbolic links. copy: duplicate files.
  --dry-run                         Print the planned actions without changing anything.
  --check-domain-skills             Report whether promote_to_user_level domain skills are at user level.
  --promote-domain-skills-from <p>  Copy missing promote_to_user_level skills, and their matching
                                    .licenses entries, from <p>/.agents/skills to the user-level skills folder.
  -h, --help                        Show this help.
EOF
}

TARGET=""
DEST=""
MODE="link"
DRY_RUN=0
CHECK_DOMAIN_SKILLS=0
PROMOTE_FROM=""
PROMOTE_SET=0

while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="${2:-}"; shift 2 ;;
    --dest) DEST="${2:-}"; shift 2 ;;
    --mode) MODE="${2:-}"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    --check-domain-skills) CHECK_DOMAIN_SKILLS=1; shift ;;
    --promote-domain-skills-from) PROMOTE_FROM="${2:-}"; PROMOTE_SET=1; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [ "$TARGET" = "project" ]; then
  echo "[deprecated] --target project was removed in v0.2.0 (ADR-0007). Project-level links under .agents/ split from the central repository and are not recreated by a fresh clone. Use a user-level target instead: --target antigravity, claude-code, or opencode. Then run uv tool install -e . from the repository root to install the dss CLI (ADR-0007, Standard 08)." >&2
  exit 1
fi

case "$TARGET" in
  antigravity|claude-code|opencode) ;;
  *) echo "Error: --target must be one of: antigravity, claude-code, opencode" >&2; exit 2 ;;
esac

case "$MODE" in
  link|copy) ;;
  *) echo "Error: --mode must be link or copy" >&2; exit 2 ;;
esac

if [ "$PROMOTE_SET" -eq 1 ] && [ -z "$PROMOTE_FROM" ]; then
  echo "Error: --promote-domain-skills-from requires a project path" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
CORE_AGENTS="$REPO_ROOT/AGENTS.md"
CORE_SKILLS="$REPO_ROOT/skills"
CORE_STANDARDS="$REPO_ROOT/standards"
CORE_DECISIONS="$REPO_ROOT/decisions"
CORE_TEMPLATES="$REPO_ROOT/templates"
ANTIGRAVITY_PLUGIN="$SCRIPT_DIR/antigravity/plugin.json"
DOMAIN_MANIFEST="$SCRIPT_DIR/domain-skills-manifest.yaml"

case "$TARGET" in
  antigravity) default_dest="$HOME/.gemini/config/plugins/drews-science-skills" ;;
  claude-code) default_dest="$HOME/.claude" ;;
  opencode) default_dest="${XDG_CONFIG_HOME:-$HOME/.config}/opencode" ;;
esac

[ -n "$DEST" ] || DEST="$default_dest"
case "$DEST" in
  /*) ;;
  *) DEST="$PWD/$DEST" ;;
esac

DOMAIN_SKILLS_DIR="$DEST/skills"
if [ "$TARGET" = "antigravity" ]; then
  DOMAIN_SKILLS_DIR="$HOME/.gemini/config/skills"
fi

LEGACY_SKILLS_DIR=""
if [ -n "$PROMOTE_FROM" ]; then
  case "$PROMOTE_FROM" in
    /*) ;;
    *) PROMOTE_FROM="$PWD/$PROMOTE_FROM" ;;
  esac
  LEGACY_SKILLS_DIR="$PROMOTE_FROM/.agents/skills"
  if [ ! -d "$LEGACY_SKILLS_DIR" ]; then
    echo "Error: no legacy skills folder found at the path given to --promote-domain-skills-from (expected a .agents/skills folder)" >&2
    exit 1
  fi
fi

owned_copy() {
  local link="$1" src="$2" child name
  if [ ! -d "$link" ] || [ -L "$link" ]; then
    return 0
  fi
  [ -d "$src" ] || return 1
  for child in "$link"/* "$link"/.[!.]*; do
    [ -e "$child" ] || [ -L "$child" ] || continue
    name="$(basename "$child")"
    [ -e "$src/$name" ] || return 1
  done
  return 0
}

link_entry() {
  local link="$1" src="$2" src_abs refresh=0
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
    if ! owned_copy "$link" "$src_abs"; then
      echo "[warn] $link holds entries that are not in the source; left unchanged (move them aside and re-run to replace it)"
      return 0
    fi
    refresh=1
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    if [ "$refresh" -eq 1 ]; then
      echo "[dry-run] refresh (replace plain copy): $link"
    fi
    echo "[dry-run] $MODE : $link -> $src_abs"
    return 0
  fi

  if [ "$refresh" -eq 1 ]; then
    rm -rf "$link"
    echo "[refresh] removed plain copy: $link"
  fi
  mkdir -p "$(dirname "$link")"
  if [ "$MODE" = "link" ]; then
    ln -s "$src_abs" "$link"
    echo "[link] $link -> $src_abs"
  else
    cp -R "$src_abs" "$link"
    echo "[copy] $link (a copy does not follow later source changes; re-run the installer to refresh it)"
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

link_bundle() {
  local base="$1"
  link_entry "$base/AGENTS.md" "$CORE_AGENTS"
  link_entry "$base/standards" "$CORE_STANDARDS"
  link_entry "$base/decisions" "$CORE_DECISIONS"
  link_entry "$base/templates" "$CORE_TEMPLATES"
}

manifest_list() {
  awk -v want="$1" '
    /^[a-z_]+:[[:space:]]*$/ { sect = $0; sub(/:.*$/, "", sect); next }
    /^[^[:space:]#]/ { sect = ""; next }
    sect == want && /^[[:space:]]+-[[:space:]]+/ {
      v = $0
      sub(/^[[:space:]]+-[[:space:]]+/, "", v)
      sub(/[[:space:]]*#.*$/, "", v)
      sub(/[[:space:]]+$/, "", v)
      print v
    }
  ' "$DOMAIN_MANIFEST"
}

check_domain_skills() {
  local name verb present=0 promoted=0 missing=0 total=0 src lic
  [ -f "$DOMAIN_MANIFEST" ] || { echo "Error: domain skills manifest not found: $DOMAIN_MANIFEST" >&2; exit 1; }
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    total=$((total + 1))
    if [ -d "$DOMAIN_SKILLS_DIR/$name" ]; then
      present=$((present + 1))
      echo "[ok]   domain skill at user level: $name"
      continue
    fi
    if [ -z "$LEGACY_SKILLS_DIR" ]; then
      missing=$((missing + 1))
      echo "[missing] domain skill not at user level: $name (use --promote-domain-skills-from to copy it)"
      continue
    fi
    src="$LEGACY_SKILLS_DIR/$name"
    if [ ! -f "$src/SKILL.md" ]; then
      missing=$((missing + 1))
      echo "[missing] domain skill not at user level and not in the legacy folder: $name"
      continue
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
      echo "[dry-run] promote: $name -> $DOMAIN_SKILLS_DIR/$name"
    else
      mkdir -p "$DOMAIN_SKILLS_DIR"
      cp -R "$src" "$DOMAIN_SKILLS_DIR/$name"
      echo "[promote] copied $name to user level"
    fi
    promoted=$((promoted + 1))
    if [ -d "$LEGACY_SKILLS_DIR/.licenses" ]; then
      for lic in "$LEGACY_SKILLS_DIR/.licenses/"*"$name"*; do
        [ -e "$lic" ] || continue
        if [ "$DRY_RUN" -eq 1 ]; then
          echo "[dry-run] license: $(basename "$lic")"
        else
          mkdir -p "$DOMAIN_SKILLS_DIR/.licenses"
          cp -R "$lic" "$DOMAIN_SKILLS_DIR/.licenses/"
          echo "[promote] license: $(basename "$lic")"
        fi
      done
    fi
  done < <(manifest_list promote_to_user_level)

  verb="promoted"
  if [ "$DRY_RUN" -eq 1 ]; then
    verb="would be promoted"
  fi
  echo "Domain skills (promote_to_user_level): $present present, $promoted $verb, $missing missing of $total."
}

echo "Target: $TARGET | Mode: $MODE | Dest: $DEST | DryRun: $DRY_RUN"

case "$TARGET" in
  antigravity)
    link_entry "$DEST/rules/AGENTS.md" "$CORE_AGENTS"
    link_entry "$DEST/skills" "$CORE_SKILLS"
    link_entry "$DEST/standards" "$CORE_STANDARDS"
    link_entry "$DEST/decisions" "$CORE_DECISIONS"
    link_entry "$DEST/templates" "$CORE_TEMPLATES"
    link_entry "$DEST/plugin.json" "$ANTIGRAVITY_PLUGIN"
    ;;
  claude-code)
    link_skills "$DEST/skills"
    link_bundle "$DEST/drews-science-skills"
    ;;
  opencode)
    link_entry "$DEST/AGENTS.md" "$CORE_AGENTS"
    link_skills "$DEST/skills"
    link_bundle "$DEST/drews-science-skills"
    ;;
esac

if [ "$CHECK_DOMAIN_SKILLS" -eq 1 ] || [ -n "$LEGACY_SKILLS_DIR" ]; then
  check_domain_skills
fi

echo "Done."
