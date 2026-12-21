"""Check and promote required user-level domain skills for mechanistic modeling.

Exit codes: 0 all required skills present (or promoted), 1 missing skills, 2 usage/manifest error.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Any, List, Optional, Sequence, Tuple

import yaml

DEFAULT_DOMAIN_SKILLS: Tuple[str, ...] = (
    "tellurium",
    "pkpd-modeling",
    "pkpd-translation",
    "sympy",
    "uncertainty-and-units",
    "quarto-authoring",
    "bio-reporting-quarto-reports",
    "statistical-reviewer",
)


class DomainSkillError(Exception):
    """Usage, manifest, or filesystem error (exit code 2)."""


def default_user_skills_dir() -> Path:
    return Path.home() / ".gemini" / "config" / "skills"


def load_required_skills(manifest: Optional[Path]) -> List[str]:
    if manifest is None:
        return list(DEFAULT_DOMAIN_SKILLS)
    if not manifest.is_file():
        raise DomainSkillError(f"manifest not found: {manifest}")
    try:
        data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise DomainSkillError(f"{manifest.name} is not valid YAML") from exc

    raw: Any = data
    if isinstance(data, dict):
        for key in ("domain_skills", "required_skills", "skills"):
            if key in data:
                raw = data[key]
                break
    if not isinstance(raw, list) or not raw:
        raise DomainSkillError(f"{manifest.name} must contain a non-empty list of skill names")

    out: List[str] = []
    for item in raw:
        if isinstance(item, str) and item.strip():
            out.append(item.strip())
        elif isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"].strip():
            out.append(item["name"].strip())
        else:
            raise DomainSkillError(f"{manifest.name} contains invalid skill entry: {item!r}")
    return list(dict.fromkeys(out))


def _skill_installed(skills_dir: Path, name: str) -> bool:
    skill_dir = skills_dir / name
    return skill_dir.is_dir() and (skill_dir / "SKILL.md").is_file()


def _find_project_skill(project_root: Path, name: str) -> Optional[Path]:
    for rel_base in (".agents/skills", "skills"):
        candidate = project_root / rel_base / name
        if candidate.is_dir() and (candidate / "SKILL.md").is_file():
            return candidate
    return None


def _matching_licenses(project_root: Path, skill_name: str) -> List[Path]:
    licenses_dir = project_root / ".licenses"
    if not licenses_dir.is_dir():
        return []
    needle = skill_name.lower()
    matched: List[Path] = []
    for item in sorted(licenses_dir.iterdir()):
        if needle in item.name.lower():
            matched.append(item)
    return matched


def _copy_entry(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def cmd_check_domain_skills(args: argparse.Namespace) -> int:
    required = load_required_skills(args.manifest)
    user_skills_dir = (args.user_skills_dir or default_user_skills_dir()).resolve()
    project_root = (args.from_project or Path.cwd()).resolve()

    present: List[str] = []
    missing: List[str] = []
    for name in required:
        if _skill_installed(user_skills_dir, name):
            present.append(name)
            print(f"OK      {name}")
        else:
            missing.append(name)
            print(f"MISSING {name}")

    if not missing:
        print(f"PASS check-domain-skills: {len(present)}/{len(required)} required skill(s) present")
        return 0

    if not args.promote:
        print(
            f"FAIL check-domain-skills: {len(missing)}/{len(required)} required skill(s) missing "
            f"from {user_skills_dir}"
        )
        return 1

    if not project_root.is_dir():
        raise DomainSkillError(f"project directory not found: {project_root}")

    failed: List[str] = []
    promoted: List[str] = []
    for name in missing:
        src_skill = _find_project_skill(project_root, name)
        if src_skill is None:
            failed.append(name)
            print(f"FAIL    {name}: not found under {project_root}/.agents/skills or {project_root}/skills")
            continue

        dst_skill = user_skills_dir / name
        lic_matches = _matching_licenses(project_root, name)
        if args.dry_run:
            print(f"DRY-RUN promote {name}: {src_skill} -> {dst_skill}")
            for lic in lic_matches:
                print(f"DRY-RUN license {lic.name} -> {user_skills_dir / '.licenses' / lic.name}")
            promoted.append(name)
            continue

        user_skills_dir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src_skill, dst_skill, dirs_exist_ok=True)
        for lic in lic_matches:
            _copy_entry(lic, user_skills_dir / ".licenses" / lic.name)
        print(f"PROMOTED {name} -> {dst_skill}")
        promoted.append(name)

    if failed:
        print(f"FAIL check-domain-skills: could not promote {', '.join(failed)}")
        return 1

    verb = "would promote" if args.dry_run else "promoted"
    print(f"PASS check-domain-skills: {verb} {len(promoted)} skill(s); {len(required)}/{len(required)} satisfied")
    return 0


def build_parser(prog: Optional[str] = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog or "dss check-domain-skills",
        description="Verify or promote required user-level domain skills.",
    )
    parser.add_argument(
        "--from-project",
        type=Path,
        help="project repository to copy missing skills and .licenses/ from (default: current directory)",
    )
    parser.add_argument(
        "--user-skills-dir",
        type=Path,
        help="user-level skills directory (default: ~/.gemini/config/skills)",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        help="optional YAML file overriding the default required domain skills list",
    )
    parser.add_argument(
        "--promote",
        action="store_true",
        help="copy missing domain skills and matching .licenses/* from --from-project into --user-skills-dir",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print planned promotion actions without copying files",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None, prog: Optional[str] = None) -> int:
    args = build_parser(prog=prog).parse_args(argv)
    try:
        return cmd_check_domain_skills(args)
    except DomainSkillError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2
