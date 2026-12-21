"""Check symbol coverage and export model_symbols.csv from model_doc.yaml.

Implements Standard 05 sections 4.2 and 4.3 without importing or executing any
Python or R model source code.

Exit codes: 0 pass, 1 validation or coverage failure, 2 usage or file error.
"""

from __future__ import annotations

import argparse
import ast
import csv
import io
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import yaml

ALLOWED_ROLES = ("driver", "ode_rhs", "step_kernel")
CSV_COLUMNS = ("symbol", "category", "units", "default", "description", "diagram_page", "kind")

_R_IDENT = r"(?:`[^`]+`|\"[^\"]+\"|[A-Za-z.][A-Za-z0-9._]*)"
_R_ASSIGN_RE = re.compile(rf"^(?P<name>{_R_IDENT})\s*(?:<-|=)\s*(?P<rhs>.*)$")
_R_FN_RE = re.compile(r"^function\s*\([^)]*\)\s*(?P<body>.*)$", re.DOTALL)


class SymbolError(Exception):
    """Usage, missing-file, or parse error (exit code 2)."""


class SymbolValidationError(Exception):
    """Validation or coverage failure (exit code 1)."""


def _split_ref(ref: str) -> Tuple[str, str]:
    for sep in ("::", "#"):
        if sep in ref:
            rel_path, _, symbol = ref.rpartition(sep)
            rel_path, symbol = rel_path.strip(), symbol.strip()
            if rel_path and symbol:
                return rel_path, symbol
            break
    raise SymbolError(f"reference '{ref}' must be 'path/to/file::SYMBOL' or 'path/to/file#SYMBOL'")


def _resolve_source_path(root: Path, rel_path: str) -> Path:
    candidate = Path(rel_path)
    if candidate.is_absolute() or rel_path.startswith(("/", "\\")) or ".." in candidate.parts:
        raise SymbolError(f"source path '{rel_path}' must be repo-relative without '..'")
    target = root / candidate
    if not target.is_file():
        raise SymbolError(f"source file not found: {rel_path}")
    return target


def _load_model_doc(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        raise SymbolError(f"model doc not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise SymbolError(f"{path.name} is not valid YAML") from exc
    if not isinstance(data, dict):
        raise SymbolError(f"{path.name} must be a YAML mapping")
    return data


def _non_empty_str(val: Any) -> Optional[str]:
    if not isinstance(val, str):
        return None
    text = val.strip()
    return text if text else None


def validate_model_doc(data: Dict[str, Any]) -> Tuple[List[str], List[Dict[str, str]]]:
    """Validate symbol sections and submodels in model_doc.yaml.

    Returns (validation_failures, symbol_rows).
    """
    failures: List[str] = []
    rows: List[Dict[str, str]] = []
    seen_symbols: Dict[str, str] = {}

    section_specs = (
        ("states", "state", True),
        ("inputs", "input", False),
        ("parameters", "parameter", True),
    )

    for section_key, category, required in section_specs:
        raw_list = data.get(section_key)
        if raw_list is None:
            if required:
                failures.append(f"[{section_key}] missing required '{section_key}' list")
            continue
        if not isinstance(raw_list, list):
            failures.append(f"[{section_key}] '{section_key}' must be a list")
            continue
        for idx, entry in enumerate(raw_list, start=1):
            label = f"{section_key}[{idx}]"
            if not isinstance(entry, dict):
                failures.append(f"[{section_key}] {label}: entry must be a mapping")
                continue
            symbol = _non_empty_str(entry.get("symbol"))
            units = _non_empty_str(entry.get("units"))
            description = _non_empty_str(entry.get("description"))
            if symbol is None:
                failures.append(f"[{section_key}] {label}: missing or empty 'symbol'")
            if units is None:
                failures.append(f"[{section_key}] {symbol or label}: missing or empty 'units' (use '[-]' if dimensionless)")
            if description is None:
                failures.append(f"[{section_key}] {symbol or label}: missing or empty 'description'")
            if symbol is not None:
                if symbol in seen_symbols:
                    failures.append(
                        f"[duplicate-symbol] '{symbol}' appears in both {seen_symbols[symbol]} and {section_key}"
                    )
                else:
                    seen_symbols[symbol] = section_key
            if symbol is not None and units is not None and description is not None:
                default_val = "" if entry.get("default") is None else str(entry.get("default"))
                diagram_page = "" if entry.get("diagram_page") is None else str(entry.get("diagram_page"))
                kind_val = _non_empty_str(entry.get("kind")) or category
                rows.append(
                    {
                        "symbol": symbol,
                        "category": category,
                        "units": units,
                        "default": default_val,
                        "description": description,
                        "diagram_page": diagram_page,
                        "kind": kind_val,
                    }
                )

    submodels = data.get("submodels")
    if submodels is None:
        failures.append("[submodels] missing required 'submodels' list")
    elif not isinstance(submodels, list):
        failures.append("[submodels] 'submodels' must be a list")
    else:
        for idx, entry in enumerate(submodels, start=1):
            label = f"submodels[{idx}]"
            if not isinstance(entry, dict):
                failures.append(f"[submodels] {label}: entry must be a mapping")
                continue
            sub_id = _non_empty_str(entry.get("id")) or label
            role = entry.get("boundary_role")
            if not isinstance(role, str) or role.strip() not in ALLOWED_ROLES:
                failures.append(
                    f"[submodels] {sub_id}: invalid boundary_role {role!r}; must be one of {', '.join(ALLOWED_ROLES)}"
                )

    return failures, rows


def _extract_ast_string_keys(node: ast.AST, rel_path: str, symbol: str) -> List[str]:
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        out: List[str] = []
        for elt in node.elts:
            if not isinstance(elt, ast.Constant) or not isinstance(elt.value, str):
                raise SymbolError(f"{rel_path}::{symbol}: all elements must be string literals")
            out.append(elt.value)
        return out
    if isinstance(node, ast.Dict):
        out = []
        for key in node.keys:
            if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
                raise SymbolError(f"{rel_path}::{symbol}: all dict keys must be string literals")
            out.append(key.value)
        return out
    raise SymbolError(
        f"{rel_path}::{symbol}: expected a tuple, list, set, or dict of string literals"
    )


def extract_python_states(root: Path, ref: str) -> List[str]:
    """Read state names from a module-level Python tuple, list, set, or dict literal."""
    rel_path, symbol = _split_ref(ref)
    target = _resolve_source_path(root, rel_path)
    source = target.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source, filename=rel_path)
    except SyntaxError as exc:
        raise SymbolError(f"{rel_path} does not parse as Python (line {exc.lineno})") from exc

    matches: List[ast.AST] = []
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            for tgt in stmt.targets:
                if isinstance(tgt, ast.Name) and tgt.id == symbol:
                    matches.append(stmt.value)
        elif isinstance(stmt, ast.AnnAssign):
            if isinstance(stmt.target, ast.Name) and stmt.target.id == symbol and stmt.value is not None:
                matches.append(stmt.value)

    if not matches:
        raise SymbolError(f"module-level declaration '{symbol}' not found in {rel_path}")
    if len(matches) > 1:
        raise SymbolError(f"'{symbol}' is assigned {len(matches)} times in {rel_path}; ambiguous")
    return _extract_ast_string_keys(matches[0], rel_path, symbol)


def _strip_r_comments(text: str) -> str:
    """Strip # comments outside single/double/backtick quotes while preserving line structure."""
    out: List[str] = []
    i = 0
    n = len(text)
    quote: Optional[str] = None
    while i < n:
        ch = text[i]
        if quote is not None:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'", "`"):
            quote = ch
            out.append(ch)
            i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _find_matching_delim(text: str, open_idx: int, open_ch: str, close_ch: str) -> int:
    depth = 0
    i = open_idx
    n = len(text)
    quote: Optional[str] = None
    while i < n:
        ch = text[i]
        if quote is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'", "`"):
            quote = ch
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise SymbolError(f"unbalanced '{open_ch}' in R source")


def _split_top_level_commas(inner: str) -> List[str]:
    parts: List[str] = []
    start = 0
    depth = 0
    i = 0
    n = len(inner)
    quote: Optional[str] = None
    while i < n:
        ch = inner[i]
        if quote is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'", "`"):
            quote = ch
        elif ch in ("(", "[", "{"):
            depth += 1
        elif ch in (")", "]", "}"):
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(inner[start:i].strip())
            start = i + 1
        i += 1
    parts.append(inner[start:].strip())
    return parts


def _unquote_r_string(token: str) -> Optional[str]:
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ('"', "'"):
        inner = token[1:-1]
        return inner.replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\")
    return None


def _parse_r_c_call(expr: str, rel_path: str, symbol: str) -> List[str]:
    expr = expr.strip()
    if not re.match(r"^c\s*\(", expr):
        raise SymbolError(f"{rel_path}::{symbol}: expected c(...) literal vector")
    open_idx = expr.find("(")
    close_idx = _find_matching_delim(expr, open_idx, "(", ")")
    inner = expr[open_idx + 1 : close_idx].strip()
    if not inner:
        return []
    out: List[str] = []
    for item in _split_top_level_commas(inner):
        if not item:
            raise SymbolError(f"{rel_path}::{symbol}: empty element in c(...)")
        if re.match(r"^c\s*\(", item):
            out.extend(_parse_r_c_call(item, rel_path, symbol))
            continue
        unquoted = _unquote_r_string(item)
        if unquoted is not None:
            out.append(unquoted)
            continue
        # Support named R vectors like c(x_1 = 0, x_2 = 0) or c("x_1" = "mg")
        eq_match = re.match(rf"^(?P<key>{_R_IDENT})\s*=\s*.+$", item, re.DOTALL)
        if eq_match:
            key = eq_match.group("key")
            if key[0] in ('"', "'", "`"):
                key = key[1:-1]
            out.append(key)
            continue
        raise SymbolError(f"{rel_path}::{symbol}: non-literal element {item!r} in c(...)")
    return out


def _extract_r_c_from_body(body: str, rel_path: str, symbol: str) -> List[str]:
    body = body.strip()
    if body.startswith("{"):
        end_brace = _find_matching_delim(body, 0, "{", "}")
        body = body[1:end_brace].strip()
    # Find c(...) calls (preferring the last one in the function body, e.g. return value)
    matches = list(re.finditer(r"(?<![A-Za-z0-9_.])c\s*\(", body))
    if not matches:
        raise SymbolError(f"{rel_path}::{symbol}: no c(...) character vector found in function body")
    last = matches[-1]
    open_idx = body.find("(", last.start())
    close_idx = _find_matching_delim(body, open_idx, "(", ")")
    return _parse_r_c_call(body[last.start() : close_idx + 1], rel_path, symbol)


def _strip_r_ident(raw: str) -> str:
    if len(raw) >= 2 and raw[0] in ('`', '"') and raw[-1] == raw[0]:
        return raw[1:-1]
    return raw


def extract_r_states(root: Path, ref: str) -> List[str]:
    """Read state names from an R top-level vector or function returning c(...)."""
    rel_path, symbol = _split_ref(ref)
    target = _resolve_source_path(root, rel_path)
    cleaned = _strip_r_comments(target.read_text(encoding="utf-8"))
    lines = cleaned.splitlines()

    # Scan top-level lines (brace depth 0) for `symbol <- ...` or `symbol = ...`
    depth = 0
    found_indices: List[int] = []
    for idx, line in enumerate(lines):
        if depth == 0:
            match = _R_ASSIGN_RE.match(line.strip())
            if match and _strip_r_ident(match.group("name")) == symbol:
                found_indices.append(idx)
        for ch in line:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth = max(0, depth - 1)

    if not found_indices:
        raise SymbolError(f"R definition '{symbol}' not found in {rel_path}")
    if len(found_indices) > 1:
        raise SymbolError(f"'{symbol}' is defined {len(found_indices)} times in {rel_path}; ambiguous")

    start_idx = found_indices[0]
    tail = "\n".join(lines[start_idx:])
    match = _R_ASSIGN_RE.match(lines[start_idx].strip())
    assert match is not None
    rhs_start = lines[start_idx].find(match.group("rhs"))
    rhs_and_rest = lines[start_idx][rhs_start:] + ("\n" + "\n".join(lines[start_idx + 1 :]) if start_idx + 1 < len(lines) else "")
    rhs_and_rest = rhs_and_rest.lstrip()

    fn_match = _R_FN_RE.match(rhs_and_rest)
    if fn_match:
        return _extract_r_c_from_body(fn_match.group("body"), rel_path, symbol)

    if re.match(r"^c\s*\(", rhs_and_rest):
        open_idx = rhs_and_rest.find("(")
        close_idx = _find_matching_delim(rhs_and_rest, open_idx, "(", ")")
        return _parse_r_c_call(rhs_and_rest[: close_idx + 1], rel_path, symbol)

    raise SymbolError(f"{rel_path}::{symbol}: expected function() {{ c(...) }} or c(...) vector")


def _compare_states(
    doc_states: Sequence[str],
    src_states: Sequence[str],
    label: str,
) -> Tuple[List[str], int, int]:
    doc_set = set(doc_states)
    src_set = set(src_states)
    failures: List[str] = []
    missing_in_doc = sorted(src_set - doc_set)
    extra_in_doc = sorted(doc_set - src_set)
    if missing_in_doc:
        failures.append(f"[state-coverage] {label}: in src but missing from model_doc.yaml: {', '.join(missing_in_doc)}")
    if extra_in_doc:
        failures.append(f"[state-coverage] {label}: in model_doc.yaml but missing from src: {', '.join(extra_in_doc)}")
    covered = len(src_set & doc_set)
    return failures, covered, len(src_set)


def render_symbols_csv(rows: Sequence[Dict[str, str]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(CSV_COLUMNS), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def cmd_check_symbols(args: argparse.Namespace) -> int:
    model_doc_path = args.model_doc
    data = _load_model_doc(model_doc_path)
    root = (args.root or model_doc_path.resolve().parent).resolve()

    failures, rows = validate_model_doc(data)
    doc_states = [row["symbol"] for row in rows if row["category"] == "state"]

    coverage_notes: List[str] = []
    for py_ref in args.py_states:
        src_states = extract_python_states(root, py_ref)
        cov_failures, covered, total = _compare_states(doc_states, src_states, py_ref)
        failures.extend(cov_failures)
        coverage_notes.append(f"{py_ref}: {covered}/{total} states covered")

    for r_ref in args.r_states:
        src_states = extract_r_states(root, r_ref)
        cov_failures, covered, total = _compare_states(doc_states, src_states, r_ref)
        failures.extend(cov_failures)
        coverage_notes.append(f"{r_ref}: {covered}/{total} states covered")

    if failures:
        for line in failures:
            print(f"FAIL {line}")
        print(f"check-symbols: {len(failures)} failure(s)")
        return 1

    cov_summary = f"; {'; '.join(coverage_notes)}" if coverage_notes else ""
    print(f"PASS check-symbols: {len(rows)} symbol(s) valid ({len(doc_states)} state(s)){cov_summary}")
    return 0


def cmd_export_symbols(args: argparse.Namespace) -> int:
    data = _load_model_doc(args.model_doc)
    failures, rows = validate_model_doc(data)
    if failures:
        for line in failures:
            print(f"FAIL {line}")
        print(f"export-symbols: {len(failures)} validation failure(s)")
        return 1

    expected_csv = render_symbols_csv(rows)
    out_path: Path = args.out

    if args.check:
        if not out_path.is_file():
            print(f"FAIL {out_path} does not exist")
            return 1
        actual_csv = out_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        if actual_csv != expected_csv:
            print(f"FAIL {out_path} does not match model_doc.yaml")
            return 1
        print(f"PASS {out_path} matches model_doc.yaml ({len(rows)} symbol(s))")
        return 0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(expected_csv)
    print(f"PASS wrote {len(rows)} symbol(s) to {out_path}")
    return 0


def build_check_parser(prog: Optional[str] = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog or "dss check-symbols",
        description="Validate model_doc.yaml symbol schema and check 100% state coverage against src/.",
    )
    parser.add_argument("--model-doc", type=Path, required=True, help="path to model_doc.yaml")
    parser.add_argument(
        "--root",
        type=Path,
        help="repository root for resolving --py-states / --r-states (default: directory of --model-doc)",
    )
    parser.add_argument(
        "--py-states",
        action="append",
        default=[],
        metavar="FILE.py::CONST",
        help="Python module-level state tuple/list/dict literal to compare against model_doc states",
    )
    parser.add_argument(
        "--r-states",
        action="append",
        default=[],
        metavar="FILE.R::FUNC_OR_VEC",
        help="R character vector c(...) or function returning c(...) to compare against model_doc states",
    )
    return parser


def build_export_parser(prog: Optional[str] = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog or "dss export-symbols",
        description="Generate or verify model_symbols.csv from model_doc.yaml.",
    )
    parser.add_argument("--model-doc", type=Path, required=True, help="path to model_doc.yaml")
    parser.add_argument("--out", type=Path, required=True, help="output path for model_symbols.csv")
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify that --out matches model_doc.yaml without overwriting",
    )
    return parser


def main_check(argv: Optional[Sequence[str]] = None, prog: Optional[str] = None) -> int:
    args = build_check_parser(prog=prog).parse_args(argv)
    try:
        return cmd_check_symbols(args)
    except SymbolError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2


def main_export(argv: Optional[Sequence[str]] = None, prog: Optional[str] = None) -> int:
    args = build_export_parser(prog=prog).parse_args(argv)
    try:
        return cmd_export_symbols(args)
    except SymbolError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2
