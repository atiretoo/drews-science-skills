"""Write and audit freeze manifests for Mode 2 (confirmatory) runs.

manifest  Record HEAD, frozen path state, the scenario, input CSVs, and optional
          files (preregistration, model doc, lockfile) by SHA-256.
audit     Re-check disk and git history against a manifest. Exits 1 on any failure
          and prints one diagnostic line per failure.

Exit codes: 0 pass, 1 verification failure, 2 usage or environment error.
Scenario, preregistration, model doc, and lockfile hashes use LF-normalized bytes.
Input CSV hashes use the exact stored bytes. All hashing is streamed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import yaml

SCHEMA_VERSION = 1
HASH_CHUNK_BYTES = 1 << 20
EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_ERROR = 2
MAX_LISTED = 10

LF_NORMALIZED = "lf-normalized"
RAW_BYTES = "raw-bytes"

_HOME_PREFIXES = (
    re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s'\"`]+"),
    re.compile(r"(?<![\w.])/(?:home|Users)/[^/\s'\"`]+"),
)
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_COMMIT_SHA = re.compile(r"^[0-9a-f]{40}$")


class VerifyError(Exception):
    """Fatal problem with inputs or the environment (exit code 2)."""


def sha256_file(path: Path, lf_normalized: bool = False, chunk_size: int = HASH_CHUNK_BYTES) -> str:
    """Stream-compute the SHA-256 hex digest of a file, optionally normalizing CRLF to LF."""
    digest = hashlib.sha256()
    carry = b""
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            if not lf_normalized:
                digest.update(chunk)
                continue
            data = carry + chunk
            carry = b"\r" if data.endswith(b"\r") else b""
            if carry:
                data = data[:-1]
            digest.update(data.replace(b"\r\n", b"\n"))
    digest.update(carry)
    return digest.hexdigest()


def _run_git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    if not cwd.is_dir():
        raise VerifyError(f"directory does not exist: {cwd}")
    try:
        return subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise VerifyError("git executable not found on PATH") from exc


def _run_git_bytes(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    if not cwd.is_dir():
        raise VerifyError(f"directory does not exist: {cwd}")
    try:
        return subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except FileNotFoundError as exc:
        raise VerifyError("git executable not found on PATH") from exc


def git_output(cwd: Path, *args: str) -> str:
    proc = _run_git(cwd, *args)
    if proc.returncode != 0:
        detail = proc.stderr.strip() or "no error output"
        raise VerifyError(f"git {' '.join(args)} failed: {detail}")
    return proc.stdout


def git_output_bytes(cwd: Path, *args: str) -> bytes:
    proc = _run_git_bytes(cwd, *args)
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", errors="replace").strip() or "no error output"
        raise VerifyError(f"git {' '.join(args)} failed: {detail}")
    return proc.stdout


def repo_root(start: Path) -> Path:
    return Path(git_output(start, "rev-parse", "--show-toplevel").strip()).resolve()


def head_sha(root: Path) -> str:
    sha = git_output(root, "rev-parse", "HEAD").strip()
    if not _COMMIT_SHA.match(sha):
        raise VerifyError(f"unexpected HEAD value: {sha!r}")
    return sha


def src_tree_sha(root: Path, commit: str) -> str:
    return git_output(root, "rev-parse", f"{commit}:src").strip()


def _optional_src_tree_sha(root: Path, commit: str) -> Optional[str]:
    proc = _run_git(root, "rev-parse", "--verify", f"{commit}:src")
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def dirty_lines(root: Path, frozen_paths: Sequence[str]) -> List[str]:
    lines = git_output(root, "status", "--porcelain", "--", *frozen_paths).splitlines()
    return [line for line in lines if line.strip()]


def src_dirty_lines(root: Path) -> List[str]:
    return dirty_lines(root, ["src"])


def _commit_exists(root: Path, sha: str) -> bool:
    return _run_git(root, "cat-file", "-e", f"{sha}^{{commit}}").returncode == 0


def _is_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    returncode = _run_git(root, "merge-base", "--is-ancestor", ancestor, descendant).returncode
    if returncode in (0, 1):
        return returncode == 0
    raise VerifyError(f"git merge-base failed with exit code {returncode}")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _summarize(lines: Sequence[str]) -> str:
    shown = "; ".join(line.strip() for line in lines[:MAX_LISTED])
    if len(lines) > MAX_LISTED:
        shown += f"; ... ({len(lines) - MAX_LISTED} more)"
    return shown


def _format_paths_summary(paths: Sequence[str]) -> str:
    formatted = [p if ("/" in p or "*" in p or "?" in p or "[" in p) else f"{p}/" for p in paths]
    return ", ".join(formatted)


def resolve_in_repo(root: Path, rel: Any) -> Path:
    if not isinstance(rel, str) or not rel.strip():
        raise VerifyError(f"path must be a non-empty string, got {rel!r}")
    if rel.startswith(("/", "\\")):
        raise VerifyError(f"path must be repo-relative: {rel}")
    candidate = Path(rel)
    if candidate.is_absolute() or candidate.drive or ".." in candidate.parts:
        raise VerifyError(f"path must be repo-relative without '..': {rel}")
    return root / candidate


def normalize_frozen_path(root: Path, raw: Any) -> str:
    """Validate and normalize a repo-relative frozen path or glob pattern."""
    resolve_in_repo(root, raw)
    normalized = str(raw).strip().replace("\\", "/").rstrip("/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    if not normalized or normalized == ".":
        raise VerifyError(f"frozen path must target a subdirectory, file, or glob, got {raw!r}")
    return normalized


def resolve_frozen_paths(root: Path, cli_paths: Sequence[str], scenario: Dict[str, Any]) -> List[str]:
    """Determine frozen_paths from CLI flags, scenario YAML, or default ['src']."""
    raw_paths: Optional[Sequence[Any]] = None
    if cli_paths:
        raw_paths = cli_paths
    elif "frozen_paths" in scenario and scenario["frozen_paths"] is not None:
        raw_spec = scenario["frozen_paths"]
        if not isinstance(raw_spec, list) or not raw_spec:
            raise VerifyError("scenario 'frozen_paths' must be a non-empty list of repo-relative paths")
        raw_paths = raw_spec
    elif (root / "src").is_dir():
        raw_paths = ["src"]
    else:
        raise VerifyError("src/ directory not found and no frozen_paths configured")

    deduped = list(dict.fromkeys(normalize_frozen_path(root, item) for item in raw_paths))
    return deduped


def frozen_tree_sha256(root: Path, frozen_paths: Sequence[str]) -> str:
    """Compute SHA-256 over sorted '<repo-rel-path>\\0<sha256>\\n' of git-tracked files under frozen_paths."""
    raw = git_output_bytes(root, "ls-files", "-z", "--", *frozen_paths)
    rels = sorted({item.decode("utf-8", errors="surrogateescape") for item in raw.split(b"\0") if item})
    if not rels:
        raise VerifyError(f"no git-tracked files matched frozen_paths: {', '.join(frozen_paths)}")
    digest = hashlib.sha256()
    for rel in rels:
        target = root / rel
        file_hash = sha256_file(target, lf_normalized=True) if target.is_file() else "MISSING"
        digest.update(f"{rel}\0{file_hash}\n".encode("utf-8"))
    return digest.hexdigest()


def repo_relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError as exc:
        raise VerifyError(f"file is outside the repository: {path.name}") from exc


def _existing_file(arg: str, label: str, root: Optional[Path] = None) -> Path:
    candidate = Path(arg)
    if root is not None and not candidate.is_absolute():
        in_repo = (root / candidate).resolve()
        if in_repo.is_file():
            return in_repo
    path = candidate.resolve()
    if not path.is_file():
        raise VerifyError(f"{label} file not found: {arg}")
    return path


def _optional_record(root: Path, arg: Optional[str], label: str, encoding: str) -> Optional[Dict[str, str]]:
    if not arg:
        return None
    path = _existing_file(arg, label, root=root)
    return {
        "path": repo_relative(path, root),
        "sha256": sha256_file(path, lf_normalized=(encoding == LF_NORMALIZED)),
        "encoding": encoding,
    }


def load_scenario(path: Path) -> Dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise VerifyError(f"scenario is not valid YAML ({path.name})") from exc
    if not isinstance(data, dict):
        raise VerifyError(f"scenario must be a YAML mapping ({path.name})")
    return data


def _scenario_mode(scenario: Dict[str, Any]) -> int:
    mode = scenario.get("mode")
    if not _is_int(mode) or mode not in (1, 2):
        raise VerifyError("scenario 'mode' must be 1 or 2")
    return mode


def pii_findings(sources: Sequence[Tuple[str, str]], input_paths: Sequence[str]) -> List[str]:
    findings = []
    for label, text in sources:
        if any(pattern.search(text) for pattern in _HOME_PREFIXES):
            findings.append(
                f"[pii-home-path] {label}: home-directory path prefix found "
                "(Standard 04 AC-04.25); value not echoed"
            )
    for rel in input_paths:
        parts = Path(rel).parts
        if parts and parts[0] in ("data", "references") and _ISO_DATE.search(parts[-1]):
            findings.append(
                f"[pii-iso-date] {rel}: ISO-style date in file name under {parts[0]}/ "
                "(Standard 04 AC-04.25)"
            )
    return findings


def cmd_manifest(args: argparse.Namespace) -> int:
    root = repo_root(Path(args.repo))
    scenario_path = _existing_file(args.scenario, "scenario", root=root)
    scenario = load_scenario(scenario_path)
    mode = _scenario_mode(scenario)
    failures: List[str] = []

    commit = head_sha(root)
    frozen_paths = resolve_frozen_paths(root, getattr(args, "frozen_paths", []) or [], scenario)
    tree_digest = frozen_tree_sha256(root, frozen_paths)
    legacy_src_tree = _optional_src_tree_sha(root, commit)
    if "src" in frozen_paths and legacy_src_tree is None:
        raise VerifyError("src/ is not committed at HEAD")

    dirty = dirty_lines(root, frozen_paths)
    if dirty and mode == 2:
        failures.append(
            f"[src-dirty] {_format_paths_summary(frozen_paths)} has uncommitted or untracked changes "
            f"({_summarize(dirty)}); commit or revert before freezing (Standard 04 AC-04.19)"
        )

    seed = scenario.get("rng_seed")
    if mode == 2 and not _is_int(seed):
        failures.append("[rng-seed] Mode 2 requires an integer rng_seed in the scenario (Standard 02 AC-02.20)")

    inputs = scenario.get("inputs") or []
    if not isinstance(inputs, list):
        raise VerifyError("scenario 'inputs' must be a list")
    input_records: List[Dict[str, Any]] = []
    for entry in inputs:
        if not isinstance(entry, dict):
            raise VerifyError("each scenario input must be a mapping")
        target = resolve_in_repo(root, entry.get("path"))
        rel = Path(str(entry.get("path"))).as_posix()
        record: Dict[str, Any] = {
            "dataset_id": str(entry.get("dataset_id")),
            "role": str(entry.get("role")),
            "path": rel,
            "sha256": None,
            "encoding": RAW_BYTES,
        }
        if not target.is_file():
            failures.append(f"[csv-missing] {rel}: referenced input not found")
        else:
            actual = sha256_file(target)
            record["sha256"] = actual
            declared = entry.get("sha256")
            if declared != actual:
                failures.append(f"[csv-sha256] {rel}: scenario declares {declared}, disk has {actual}")
        input_records.append(record)

    manifest: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "mode": mode,
        "scenario_id": str(scenario.get("scenario_id")),
        "model_version": str(scenario.get("model_version")),
        "freeze_tag": None if scenario.get("freeze_tag") is None else str(scenario.get("freeze_tag")),
        "rng_seed": seed if _is_int(seed) else None,
        "code": {
            "commit_sha": commit,
            "frozen_paths": frozen_paths,
            "frozen_tree_sha256": tree_digest,
            "src_tree_sha": legacy_src_tree,
            "src_dirty": bool(dirty),
        },
        "scenario": {
            "path": repo_relative(scenario_path, root),
            "sha256": sha256_file(scenario_path, lf_normalized=True),
            "encoding": LF_NORMALIZED,
        },
        "preregistration": _optional_record(root, args.prereg, "preregistration", LF_NORMALIZED),
        "inputs": input_records,
        "model_doc": _optional_record(root, args.model_doc, "model doc", LF_NORMALIZED),
        "lockfile": _optional_record(root, args.lockfile, "lockfile", LF_NORMALIZED),
        "pii_scan": None,
    }

    if args.check_pii:
        sources: List[Tuple[str, str]] = [("scenario", scenario_path.read_text(encoding="utf-8", errors="replace"))]
        for label, arg in (("preregistration", args.prereg), ("model-doc", args.model_doc)):
            if arg:
                sources.append(
                    (label, _existing_file(arg, label, root=root).read_text(encoding="utf-8", errors="replace"))
                )
        sources.append(("manifest", json.dumps(manifest, sort_keys=True)))
        findings = pii_findings(sources, [record["path"] for record in input_records])
        manifest["pii_scan"] = {"scanned": [label for label, _ in sources], "findings": len(findings)}
        failures.extend(findings)

    if failures:
        for line in failures:
            print(f"FAIL {line}")
        print(f"manifest not written: {len(failures)} failure(s)")
        return EXIT_FAIL

    text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"PASS manifest written: {args.out} (mode {mode}, commit {commit[:12]}, {len(input_records)} input(s))")
    else:
        sys.stdout.write(text)
    return EXIT_PASS


def load_manifest(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        raise VerifyError(f"manifest not found: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise VerifyError(f"manifest is not valid JSON (line {exc.lineno})") from exc
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise VerifyError("manifest is not a schema_version 1 freeze manifest")
    for key in ("mode", "code", "scenario", "inputs"):
        if key not in data:
            raise VerifyError(f"manifest is missing '{key}'")
    code = data["code"]
    if not isinstance(code, dict) or not _COMMIT_SHA.match(str(code.get("commit_sha", ""))):
        raise VerifyError("manifest code.commit_sha must be 40 lowercase hex characters")
    if not isinstance(data["inputs"], list):
        raise VerifyError("manifest 'inputs' must be a list")
    return data


def _check_recorded_file(root: Path, rec: Any, kind: str, failures: List[str]) -> None:
    if not isinstance(rec, dict):
        raise VerifyError(f"manifest {kind} record is malformed")
    rel = rec.get("path")
    target = resolve_in_repo(root, rel)
    if not target.is_file():
        failures.append(f"[{kind}-missing] {rel}: recorded file not found on disk")
        return
    expected = rec.get("sha256")
    actual = sha256_file(target, lf_normalized=(rec.get("encoding") == LF_NORMALIZED))
    if actual != expected:
        failures.append(f"[{kind}-sha256] {rel}: manifest records {expected}, disk has {actual}")


def audit_manifest(manifest: Dict[str, Any], root: Path) -> List[str]:
    failures: List[str] = []
    code = manifest["code"]
    frozen = code["commit_sha"]
    mode = manifest["mode"]
    raw_frozen_paths = code.get("frozen_paths")
    if raw_frozen_paths is None:
        frozen_paths = ["src"]
    else:
        if not isinstance(raw_frozen_paths, list) or not raw_frozen_paths:
            raise VerifyError("manifest code.frozen_paths must be a non-empty list")
        frozen_paths = [normalize_frozen_path(root, p) for p in raw_frozen_paths]

    for rec in manifest["inputs"]:
        _check_recorded_file(root, rec, "csv", failures)
    _check_recorded_file(root, manifest["scenario"], "scenario", failures)
    for key, kind in (("preregistration", "prereg"), ("model_doc", "model-doc"), ("lockfile", "lockfile")):
        if manifest.get(key) is not None:
            _check_recorded_file(root, manifest[key], kind, failures)

    dirty = dirty_lines(root, frozen_paths)
    if dirty:
        failures.append(
            f"[src-dirty] {_format_paths_summary(frozen_paths)} has uncommitted or untracked changes "
            f"({_summarize(dirty)}); commit, revert, or create a new freeze"
        )

    expected_frozen_tree = code.get("frozen_tree_sha256")
    if expected_frozen_tree is not None or raw_frozen_paths is not None:
        try:
            actual_frozen_tree = frozen_tree_sha256(root, frozen_paths)
        except VerifyError as exc:
            actual_frozen_tree = None
            failures.append(f"[frozen-tree] {exc}")
        if actual_frozen_tree is not None and actual_frozen_tree != expected_frozen_tree:
            failures.append(
                f"[frozen-tree] frozen tree digest is {actual_frozen_tree}, "
                f"manifest records {expected_frozen_tree}"
            )

    head = head_sha(root)
    if not _commit_exists(root, frozen):
        failures.append(f"[freeze-commit] {frozen} is not a commit in this repository")
    elif not _is_ancestor(root, frozen, head):
        failures.append(
            f"[freeze-commit] {frozen} is not an ancestor of HEAD {head}; "
            "history was rewritten or the wrong repository is checked"
        )
    else:
        changed = git_output(root, "log", "--format=%H", f"{frozen}..HEAD", "--", *frozen_paths).split()
        if changed:
            failures.append(
                f"[src-changed] {len(changed)} commit(s) touched {_format_paths_summary(frozen_paths)} "
                f"after freeze {frozen[:12]}, most recent {changed[0][:12]}; "
                "create a new freeze and manifest, or revert (Standard 04 AC-04.4, AC-04.5)"
            )
        if code.get("src_tree_sha") is not None:
            frozen_tree = _optional_src_tree_sha(root, frozen)
            if frozen_tree != code.get("src_tree_sha"):
                failures.append(
                    f"[src-tree] src/ tree at {frozen[:12]} is {frozen_tree}, manifest records {code.get('src_tree_sha')}"
                )

    if mode == 2:
        if not _is_int(manifest.get("rng_seed")):
            failures.append(
                "[rng-seed] Mode 2 manifest has no integer rng_seed; confirmatory runs require a fixed root seed "
                "(Standard 02 AC-02.20)"
            )
        if code.get("src_dirty") is True:
            failures.append("[src-dirty] Mode 2 manifest was written from a dirty frozen tree")
    elif mode != 1:
        failures.append(f"[mode] manifest mode must be 1 or 2, found {mode!r}")
    return failures


def cmd_audit(args: argparse.Namespace) -> int:
    root = repo_root(Path(args.repo))
    manifest_path = _existing_file(args.manifest, "manifest", root=root)
    manifest = load_manifest(manifest_path)
    failures = audit_manifest(manifest, root)
    if failures:
        for line in failures:
            print(f"FAIL {line}")
        print(f"audit: {len(failures)} failure(s) against manifest {Path(args.manifest).name}")
        return EXIT_FAIL
    commit = manifest["code"]["commit_sha"]
    print(
        f"PASS audit: mode {manifest['mode']}, freeze {commit[:12]}, "
        f"{len(manifest['inputs'])} input(s) verified"
    )
    return EXIT_PASS


def build_parser(prog: Optional[str] = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog or "verify_freeze.py",
        description="Write and audit Mode 2 freeze manifests.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    man = sub.add_parser("manifest", help="record a freeze manifest for a scenario")
    man.add_argument("--scenario", required=True, help="path to the scenario-config YAML")
    man.add_argument("--prereg", help="preregistration document (LF-normalized SHA-256)")
    man.add_argument("--model-doc", help="model documentation file (LF-normalized SHA-256)")
    man.add_argument("--lockfile", help="lockfile such as uv.lock (LF-normalized SHA-256)")
    man.add_argument(
        "--frozen-path",
        action="append",
        dest="frozen_paths",
        default=[],
        help="repo-relative path or glob to freeze (repeatable; default: scenario frozen_paths or src/)",
    )
    man.add_argument("--out", help="write the manifest JSON to this path; default prints to stdout")
    man.add_argument("--repo", default=".", help="repository directory (default: current directory)")
    man.add_argument(
        "--check-pii",
        action="store_true",
        help="fail on home-directory path prefixes and on ISO dates in data/ or references/ file names",
    )

    aud = sub.add_parser("audit", help="verify disk and git history against a manifest")
    aud.add_argument("--manifest", required=True, help="manifest JSON written by the manifest subcommand")
    aud.add_argument("--repo", default=".", help="repository directory (default: current directory)")
    return parser


def main(argv: Optional[Sequence[str]] = None, prog: Optional[str] = None) -> int:
    args = build_parser(prog=prog).parse_args(argv)
    try:
        if args.command == "manifest":
            return cmd_manifest(args)
        return cmd_audit(args)
    except VerifyError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
