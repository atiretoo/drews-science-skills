"""Extract boundary-function narratives for model documentation.

Implements Option C+ (ADR-0006) and Standard 05 section 4.2. Only functions whose
boundary role is driver, ode_rhs, or step_kernel are extracted. Helpers and utilities
are rejected. By default, Standard 05 AC-05.6 in-function role tags (model_role: or
@modelRole) are required; pass --allow-untagged to inspect untagged third-party code.

Python sources are read with the ast module, so nothing is imported or executed.
R sources are read with a pure Python reader of roxygen2 blocks, so no R runtime
is needed.

Exit codes: 0 success, 1 extraction or validation failure, 2 usage error.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import textwrap
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import yaml

ALLOWED_ROLES = ("driver", "ode_rhs", "step_kernel")
FORBIDDEN_ROLES = ("helper", "utility")
PY_NARRATIVE_HEADERS = ("Model Narrative", "ODD Submodel", "Narrative")
PY_ROLE_TAG = re.compile(r"^\s*model_role:\s*(\S+)\s*$")
PY_SECTION_HEADER = re.compile(r"^[A-Za-z][A-Za-z ]*:\s*$")
R_FUNCTION = re.compile(
    r"^\s*(?P<name>`[^`]+`|\"[^\"]+\"|[A-Za-z.][A-Za-z0-9._]*)\s*(?:<-|=)\s*function\s*\("
)


class ExtractionError(Exception):
    """A boundary function cannot be resolved, or its narrative is invalid."""


@dataclass
class Narrative:
    id: str
    code_ref: str
    boundary_role: str
    location: str
    signature: str
    narrative_source: str
    narrative: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Outcome:
    id: str
    code_ref: str
    narrative: Optional[Narrative] = None
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.narrative is not None and self.error is None


@dataclass
class _RoxygenTag:
    name: str
    rest: str
    body: List[str]


def validate_role(role: Any) -> str:
    if not isinstance(role, str) or not role.strip():
        raise ExtractionError(f"boundary role is missing; allowed roles: {', '.join(ALLOWED_ROLES)}")
    value = role.strip()
    if value in FORBIDDEN_ROLES:
        raise ExtractionError(f"boundary role '{value}' is rejected; helpers and utilities are never extracted")
    if value not in ALLOWED_ROLES:
        raise ExtractionError(f"unknown boundary role '{value}'; allowed roles: {', '.join(ALLOWED_ROLES)}")
    return value


def split_code_ref(code_ref: str) -> Tuple[str, str]:
    for separator in ("::", "#"):
        if separator in code_ref:
            path, _, symbol = code_ref.rpartition(separator)
            path, symbol = path.strip(), symbol.strip()
            if path and symbol:
                return path, symbol
            break
    raise ExtractionError(
        f"code reference '{code_ref}' must be 'path/to/file.py::function' or 'path/to/file.py#function'"
    )


def code_ref_text(raw: Any) -> str:
    if isinstance(raw, str):
        return raw.strip()
    if isinstance(raw, dict) and isinstance(raw.get("path"), str) and isinstance(raw.get("symbol"), str):
        return f"{raw['path']}::{raw['symbol']}"
    raise ExtractionError("code_ref must be a 'path::function' string or a mapping with path and symbol")


def _block_text(lines: Sequence[str]) -> str:
    return textwrap.dedent("\n".join(lines)).strip()


def _drop_lines(text: str, pattern: re.Pattern) -> str:
    return "\n".join(line for line in text.splitlines() if not pattern.match(line)).strip()


def _require_narrative(text: str, location: str) -> str:
    if not text.strip():
        raise ExtractionError(f"{location}: narrative is empty")
    return text


def _reconcile_role(
    declared: Optional[str],
    tagged: Optional[str],
    location: str,
    allow_untagged: bool = False,
) -> str:
    if declared is None and tagged is None:
        raise ExtractionError(f"{location}: no boundary role; pass --role or add a model_role: or @modelRole tag")
    role = validate_role(declared if declared is not None else tagged)
    if tagged is None:
        if not allow_untagged:
            raise ExtractionError(
                f"{location}: missing required in-function role tag (model_role: {role} or @modelRole {role}) "
                "(Standard 05 AC-05.6); pass --allow-untagged to inspect untagged code"
            )
        return role
    if validate_role(tagged) != role:
        raise ExtractionError(f"{location}: role tag '{tagged.strip()}' does not match declared role '{role}'")
    return role


def _read_text(file_path: Path, rel_path: str) -> str:
    if not file_path.is_file():
        raise ExtractionError(f"source file not found: {rel_path}")
    return file_path.read_text(encoding="utf-8")


def _python_functions(body: Sequence[ast.stmt], prefix: str = "") -> List[Tuple[str, Any]]:
    found: List[Tuple[str, Any]] = []
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.append((prefix + node.name, node))
        elif isinstance(node, ast.ClassDef):
            found.extend(_python_functions(node.body, prefix + node.name + "."))
    return found


def _python_role_tag(doc: str) -> Optional[str]:
    for line in doc.splitlines():
        match = PY_ROLE_TAG.match(line)
        if match:
            return match.group(1)
    return None


def _python_section(lines: List[str], name: str) -> Optional[str]:
    header = re.compile(r"^" + re.escape(name) + r"\s*:[ \t]*(.*)$")
    for index, line in enumerate(lines):
        match = header.match(line)
        if match is None:
            continue
        inline = match.group(1).strip()
        body: List[str] = []
        for following in lines[index + 1:]:
            if following.strip() and not following[0].isspace() and PY_SECTION_HEADER.match(following):
                break
            body.append(following)
        return "\n".join(part for part in (inline, _block_text(body)) if part)
    return None


def _python_narrative(doc: str) -> Tuple[str, str]:
    lines = doc.splitlines()
    for name in PY_NARRATIVE_HEADERS:
        section = _python_section(lines, name)
        if section is not None:
            return _drop_lines(section, PY_ROLE_TAG), f"docstring-section:{name}"
    return _drop_lines(doc, PY_ROLE_TAG), "docstring"


def _python_signature(node: Any) -> str:
    keyword = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    returns = f" -> {ast.unparse(node.returns)}" if node.returns is not None else ""
    return f"{keyword} {node.name}({ast.unparse(node.args)}){returns}"


def _resolve_python(
    entry_id: str,
    code_ref: str,
    file_path: Path,
    rel_path: str,
    symbol: str,
    declared: Optional[str],
    allow_untagged: bool = False,
) -> Narrative:
    source = _read_text(file_path, rel_path)
    try:
        tree = ast.parse(source, filename=rel_path)
    except SyntaxError as exc:
        raise ExtractionError(f"{rel_path} does not parse as Python (line {exc.lineno})") from exc
    matches = [node for name, node in _python_functions(tree.body) if name == symbol]
    if not matches:
        raise ExtractionError(f"function '{symbol}' not found in {rel_path}")
    if len(matches) > 1:
        raise ExtractionError(f"'{symbol}' is defined {len(matches)} times in {rel_path}; reference is ambiguous")
    node = matches[0]
    location = f"{rel_path}:{node.lineno}-{node.end_lineno or node.lineno}"
    doc = ast.get_docstring(node, clean=True)
    if doc is None or not doc.strip():
        raise ExtractionError(f"'{symbol}' at {location} has an empty or missing docstring")
    role = _reconcile_role(declared, _python_role_tag(doc), location, allow_untagged=allow_untagged)
    text, source_kind = _python_narrative(doc)
    _require_narrative(text, location)
    return Narrative(
        id=entry_id,
        code_ref=code_ref,
        boundary_role=role,
        location=location,
        signature=_python_signature(node),
        narrative_source=source_kind,
        narrative=text,
    )


def _r_definition_name(line: str) -> Optional[str]:
    match = R_FUNCTION.match(line)
    if match is None:
        return None
    name = match.group("name")
    if name[0] in "`\"":
        return name[1:-1]
    return name


def _strip_roxygen_prefix(line: str) -> str:
    text = line.lstrip()[2:]
    return text[1:] if text.startswith(" ") else text


def _parse_roxygen(raw_lines: Sequence[str]) -> Tuple[List[str], List[_RoxygenTag]]:
    prose: List[str] = []
    tags: List[_RoxygenTag] = []
    for raw in raw_lines:
        line = _strip_roxygen_prefix(raw)
        if line.startswith("@"):
            name, _, rest = line.partition(" ")
            tags.append(_RoxygenTag(name, rest.strip(), []))
        elif tags:
            tags[-1].body.append(line)
        else:
            prose.append(line)
    return prose, tags


def _roxygen_narrative(prose: List[str], tags: List[_RoxygenTag]) -> Tuple[str, str]:
    for tag in tags:
        title = tag.rest.rstrip(":").strip().lower()
        if tag.name == "@section" and title == "model narrative":
            return _block_text(tag.body), "roxygen-section"
    for tag in tags:
        if tag.name == "@model-narrative":
            return _block_text([tag.rest] + tag.body), "roxygen-tag"
    details: List[str] = []
    for tag in tags:
        if tag.name == "@details":
            details.extend([tag.rest] + tag.body)
    return _block_text(list(prose) + [""] + details), "roxygen-body"


def _resolve_r(
    entry_id: str,
    code_ref: str,
    file_path: Path,
    rel_path: str,
    symbol: str,
    declared: Optional[str],
    allow_untagged: bool = False,
) -> Narrative:
    lines = _read_text(file_path, rel_path).splitlines()
    starts = [index for index, line in enumerate(lines) if _r_definition_name(line) == symbol]
    if not starts:
        raise ExtractionError(f"function '{symbol}' not found in {rel_path}")
    if len(starts) > 1:
        raise ExtractionError(f"'{symbol}' is defined {len(starts)} times in {rel_path}; reference is ambiguous")
    index = starts[0]
    location = f"{rel_path}:{index + 1}"
    block: List[str] = []
    cursor = index - 1
    while cursor >= 0 and lines[cursor].lstrip().startswith("#'"):
        block.insert(0, lines[cursor])
        cursor -= 1
    if not block:
        raise ExtractionError(f"{location} has no roxygen2 block (#') directly above '{symbol}'")
    prose, tags = _parse_roxygen(block)
    tagged = next((tag.rest for tag in tags if tag.name == "@modelRole"), None)
    role = _reconcile_role(declared, tagged, location, allow_untagged=allow_untagged)
    text, source_kind = _roxygen_narrative(prose, tags)
    _require_narrative(text, location)
    return Narrative(
        id=entry_id,
        code_ref=code_ref,
        boundary_role=role,
        location=location,
        signature=lines[index].strip().rstrip("{").strip(),
        narrative_source=source_kind,
        narrative=text,
    )


def resolve_ref(
    root: Path,
    entry_id: Optional[str],
    code_ref: str,
    declared_role: Optional[str],
    allow_untagged: bool = False,
) -> Narrative:
    rel_path, symbol = split_code_ref(code_ref)
    if Path(rel_path).is_absolute() or rel_path.startswith(("/", "\\")):
        raise ExtractionError(f"code_ref path '{rel_path}' must be repo-relative, not absolute")
    if declared_role is not None:
        declared_role = validate_role(declared_role)
    file_path = root / rel_path
    suffix = Path(rel_path).suffix.lower()
    identifier = entry_id or symbol
    if suffix == ".py":
        return _resolve_python(
            identifier, code_ref, file_path, rel_path, symbol, declared_role, allow_untagged=allow_untagged
        )
    if suffix == ".r":
        return _resolve_r(
            identifier, code_ref, file_path, rel_path, symbol, declared_role, allow_untagged=allow_untagged
        )
    raise ExtractionError(f"unsupported source file '{rel_path}'; use a .py or .R file")


def load_submodels(model_doc: Path) -> List[Any]:
    if not model_doc.is_file():
        raise ExtractionError(f"model doc not found: {model_doc.name}")
    try:
        data = yaml.safe_load(model_doc.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ExtractionError(f"{model_doc.name} is not valid YAML") from exc
    submodels = data.get("submodels") if isinstance(data, dict) else None
    if not isinstance(submodels, list):
        raise ExtractionError(f"{model_doc.name}: 'submodels' must be a list")
    return submodels


def collect_outcomes(
    submodels: Sequence[Any],
    root: Path,
    extract_only: bool,
    allow_untagged: bool = False,
) -> List[Outcome]:
    outcomes: List[Outcome] = []
    for index, entry in enumerate(submodels, start=1):
        if not isinstance(entry, dict):
            outcomes.append(Outcome(f"submodels[{index}]", "", error="entry is not a mapping"))
            continue
        entry_id = str(entry.get("id", f"submodels[{index}]"))
        if extract_only and entry.get("extract_narrative") is not True:
            continue
        shown = str(entry.get("code_ref", ""))
        try:
            code_ref = code_ref_text(entry.get("code_ref"))
            shown = code_ref
            declared = validate_role(entry.get("boundary_role"))
            narrative = resolve_ref(root, entry_id, code_ref, declared, allow_untagged=allow_untagged)
            outcomes.append(Outcome(entry_id, code_ref, narrative=narrative))
        except ExtractionError as exc:
            outcomes.append(Outcome(entry_id, shown, error=str(exc)))
    return outcomes


def _ref_outcome(root: Path, code_ref: str, role: Optional[str], allow_untagged: bool = False) -> Outcome:
    try:
        narrative = resolve_ref(root, None, code_ref, role, allow_untagged=allow_untagged)
        return Outcome(narrative.id, code_ref, narrative=narrative)
    except ExtractionError as exc:
        return Outcome(code_ref, code_ref, error=str(exc))


def render_json(narratives: Sequence[Narrative]) -> str:
    return json.dumps([narrative.to_dict() for narrative in narratives], indent=2) + "\n"


def render_markdown(narratives: Sequence[Narrative]) -> str:
    blocks = []
    for narrative in narratives:
        blocks.append(
            f"### {narrative.id} ({narrative.boundary_role})\n\n"
            f"`{narrative.code_ref}` at `{narrative.location}`\n\n"
            f"`{narrative.signature}`\n\n"
            f"{narrative.narrative}\n"
        )
    return "\n".join(blocks)


def render_check(outcomes: Sequence[Outcome], fmt: str) -> str:
    if fmt == "json":
        rows = [
            {
                "id": outcome.id,
                "code_ref": outcome.code_ref,
                "status": "pass" if outcome.ok else "fail",
                "boundary_role": outcome.narrative.boundary_role if outcome.narrative else None,
                "location": outcome.narrative.location if outcome.narrative else None,
                "error": outcome.error,
            }
            for outcome in outcomes
        ]
        return json.dumps(rows, indent=2) + "\n"
    lines = []
    for outcome in outcomes:
        if outcome.ok and outcome.narrative is not None:
            lines.append(f"PASS  {outcome.id}  {outcome.narrative.boundary_role}  {outcome.narrative.location}")
        else:
            lines.append(f"FAIL  {outcome.id}  {outcome.error}")
    passed = sum(1 for outcome in outcomes if outcome.ok)
    lines.append(f"{passed}/{len(outcomes)} boundary functions resolved with non-empty narratives")
    return "\n".join(lines) + "\n"


def build_parser(prog: Optional[str] = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Extract boundary-function narratives (Standard 05, Option C+).",
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--model-doc", type=Path, metavar="PATH", help="model_doc.yaml whose submodels list is read")
    source.add_argument(
        "--ref",
        metavar="PATH#FUNC",
        help="one boundary function: path.py::func, path.py#func, path.R::func, or path.R#func",
    )
    parser.add_argument("--role", help="boundary role for --ref: driver, ode_rhs, or step_kernel")
    parser.add_argument(
        "--root",
        type=Path,
        help="directory that code_ref paths are relative to (default: directory of --model-doc, or the working directory)",
    )
    parser.add_argument("--format", choices=("json", "md"), default="json", help="output format (default: json)")
    parser.add_argument(
        "--check",
        action="store_true",
        help="report every declared submodel; exit 0 only if all resolve with non-empty narratives",
    )
    parser.add_argument(
        "--allow-untagged",
        action="store_true",
        help="allow inspecting functions that lack an in-function model_role: or @modelRole tag",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None, prog: Optional[str] = None) -> int:
    parser = build_parser(prog=prog)
    args = parser.parse_args(argv)
    if args.model_doc is not None and args.role is not None:
        parser.error("--role applies only to --ref; model_doc.yaml declares boundary_role per submodel")
    try:
        if args.ref is not None:
            root = args.root or Path.cwd()
            outcomes = [_ref_outcome(root, args.ref, args.role, allow_untagged=args.allow_untagged)]
        else:
            root = args.root or args.model_doc.resolve().parent
            outcomes = collect_outcomes(
                load_submodels(args.model_doc),
                root,
                extract_only=not args.check,
                allow_untagged=args.allow_untagged,
            )
            if not outcomes:
                raise ExtractionError(
                    "model_doc.yaml declares no submodels" if args.check
                    else "no submodels have extract_narrative: true"
                )
    except ExtractionError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1

    if args.check:
        sys.stdout.write(render_check(outcomes, args.format))
        return 0 if all(outcome.ok for outcome in outcomes) else 1

    failures = [outcome for outcome in outcomes if not outcome.ok]
    if failures:
        for outcome in failures:
            sys.stderr.write(f"error: {outcome.id}: {outcome.error}\n")
        return 1
    narratives = [outcome.narrative for outcome in outcomes if outcome.narrative is not None]
    if args.format == "json":
        sys.stdout.write(render_json(narratives))
    else:
        sys.stdout.write(render_markdown(narratives))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    raise SystemExit(main())
