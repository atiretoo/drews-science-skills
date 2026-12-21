from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "skills" / "mechanistic-prereg-and-freeze" / "scripts" / "verify_freeze.py"

CSV_TEXT = "time,response\n0.0,1.0\n1.0,0.5\n"
SRC_TEXT = "def rhs(x):\n    return -x\n"
LOCK_TEXT = "version = 1\n"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def _scenario_text(
    input_path: str = "data/processed/cal.csv",
    input_sha: Optional[str] = None,
    mode: int = 2,
    seed: Optional[int] = 12345,
) -> str:
    if input_sha is None:
        input_sha = _sha256(CSV_TEXT.encode("utf-8"))
    doc: Dict[str, Any] = {
        "scenario_id": "decay-stage1",
        "model_version": "0.1.0",
        "mode": mode,
        "result_label": "confirmatory-stage1" if mode == 2 else "exploratory",
        "freeze_tag": "v0.1.0" if mode == 2 else None,
        "inputs": [
            {"dataset_id": "ds_cal_01", "path": input_path, "sha256": input_sha, "role": "calibration"},
        ],
    }
    if seed is not None:
        doc["rng_seed"] = seed
    return yaml.safe_dump(doc, sort_keys=False)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "freeze-test@example.invalid")
    _git(root, "config", "user.name", "freeze-test")
    _git(root, "config", "core.autocrlf", "false")
    _write(root / "src" / "model.py", SRC_TEXT)
    _write(root / "data" / "processed" / "cal.csv", CSV_TEXT)
    _write(root / "scenarios" / "stage1.yaml", _scenario_text())
    _write(root / "uv.lock", LOCK_TEXT)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "freeze candidate")
    return root


def _run(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )


def _manifest(repo: Path, tmp_path: Path, *extra: str, name: str = "manifest.json") -> Path:
    out = tmp_path / name
    proc = _run(repo, "manifest", "--scenario", "scenarios/stage1.yaml", "--out", str(out), *extra)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return out


def _load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data: Dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _load_module():
    spec = importlib.util.spec_from_file_location("verify_freeze", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_clean_freeze_passes_manifest_and_audit(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path, "--lockfile", "uv.lock")
    manifest = _load(out)

    assert manifest["mode"] == 2
    assert manifest["rng_seed"] == 12345
    assert manifest["code"]["commit_sha"] == _git(repo, "rev-parse", "HEAD")
    assert manifest["code"]["src_dirty"] is False
    assert manifest["scenario"]["sha256"] == _sha256(_scenario_text().encode("utf-8"))
    assert manifest["inputs"][0]["sha256"] == _sha256(CSV_TEXT.encode("utf-8"))
    assert manifest["lockfile"]["sha256"] == _sha256(LOCK_TEXT.encode("utf-8"))

    audit = _run(repo, "audit", "--manifest", str(out))
    assert audit.returncode == 0, audit.stdout + audit.stderr
    assert "PASS audit" in audit.stdout


def test_manifest_contains_no_absolute_local_paths(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path, "--lockfile", "uv.lock", "--check-pii")
    text = out.read_text(encoding="utf-8")

    assert repo.as_posix() not in text
    assert str(repo) not in text
    assert str(tmp_path) not in text
    assert _load(out)["pii_scan"]["findings"] == 0


def test_audit_detects_uncommitted_src_edit(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path)
    _write(repo / "src" / "model.py", SRC_TEXT + "# uncommitted drift\n")

    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[src-dirty]" in proc.stdout


def test_audit_detects_committed_src_edit_after_freeze(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path)
    _write(repo / "src" / "model.py", SRC_TEXT + "# committed drift\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "edit src after freeze")

    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[src-changed]" in proc.stdout
    assert "touched src/" in proc.stdout


def test_audit_detects_csv_tampering(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path)
    _write(repo / "data" / "processed" / "cal.csv", CSV_TEXT + "2.0,0.25\n")

    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[csv-sha256]" in proc.stdout
    assert "cal.csv" in proc.stdout


def test_audit_detects_missing_csv(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path)
    (repo / "data" / "processed" / "cal.csv").unlink()

    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[csv-missing]" in proc.stdout


def test_audit_detects_scenario_edit(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path)
    _write(repo / "scenarios" / "stage1.yaml", _scenario_text() + "# edited after freeze\n")

    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[scenario-sha256]" in proc.stdout


def test_scenario_hash_is_line_ending_insensitive(repo: Path, tmp_path: Path) -> None:
    _write(repo / "scenarios" / "stage1.yaml", _scenario_text().replace("\n", "\r\n"))

    out = _manifest(repo, tmp_path)
    manifest = _load(out)

    assert manifest["scenario"]["sha256"] == _sha256(_scenario_text().encode("utf-8"))
    assert _run(repo, "audit", "--manifest", str(out)).returncode == 0


def test_manifest_refuses_mode2_without_seed(repo: Path, tmp_path: Path) -> None:
    _write(repo / "scenarios" / "stage1.yaml", _scenario_text(seed=None))
    out = tmp_path / "manifest.json"

    proc = _run(repo, "manifest", "--scenario", "scenarios/stage1.yaml", "--out", str(out))
    assert proc.returncode == 1
    assert "[rng-seed]" in proc.stdout
    assert not out.exists()


def test_audit_detects_missing_mode2_seed_in_manifest(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path)
    manifest = _load(out)
    manifest["rng_seed"] = None
    _save(out, manifest)

    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[rng-seed]" in proc.stdout
    assert "sha256" not in proc.stdout


def test_manifest_refuses_mode2_with_dirty_src(repo: Path, tmp_path: Path) -> None:
    _write(repo / "src" / "model.py", SRC_TEXT + "# dirty\n")
    out = tmp_path / "manifest.json"

    proc = _run(repo, "manifest", "--scenario", "scenarios/stage1.yaml", "--out", str(out))
    assert proc.returncode == 1
    assert "[src-dirty]" in proc.stdout
    assert not out.exists()


def test_mode1_allows_dirty_src_but_audit_flags_it(repo: Path, tmp_path: Path) -> None:
    _write(repo / "scenarios" / "stage1.yaml", _scenario_text(mode=1, seed=None))
    _write(repo / "src" / "model.py", SRC_TEXT + "# exploratory edit\n")
    out = _manifest(repo, tmp_path)

    assert _load(out)["code"]["src_dirty"] is True
    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[src-dirty]" in proc.stdout


def test_declared_input_hash_mismatch_fails_manifest(repo: Path, tmp_path: Path) -> None:
    _write(repo / "scenarios" / "stage1.yaml", _scenario_text(input_sha="0" * 64))
    out = tmp_path / "manifest.json"

    proc = _run(repo, "manifest", "--scenario", "scenarios/stage1.yaml", "--out", str(out))
    assert proc.returncode == 1
    assert "[csv-sha256]" in proc.stdout
    assert "declares" in proc.stdout
    assert not out.exists()


def test_audit_rejects_frozen_commit_not_in_history(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path)
    manifest = _load(out)
    manifest["code"]["commit_sha"] = "0" * 40
    _save(out, manifest)

    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[freeze-commit]" in proc.stdout


@pytest.mark.parametrize(
    "fixture_path",
    [
        "\\".join(["C:", "Users", "fixture", "run.csv"]),
        "/".join(["", "home", "fixture", "run.csv"]),
    ],
    ids=["windows-profile", "posix-home"],
)
def test_pii_scan_flags_home_directory_prefix(repo: Path, tmp_path: Path, fixture_path: str) -> None:
    _write(repo / "docs" / "model.md", f"Calibration file: {fixture_path}\n")
    out = tmp_path / "manifest.json"

    proc = _run(
        repo,
        "manifest",
        "--scenario",
        "scenarios/stage1.yaml",
        "--model-doc",
        "docs/model.md",
        "--check-pii",
        "--out",
        str(out),
    )
    assert proc.returncode == 1
    assert "[pii-home-path]" in proc.stdout
    assert "fixture" not in proc.stdout
    assert not out.exists()


def test_pii_scan_flags_iso_date_in_data_file_name(repo: Path, tmp_path: Path) -> None:
    dated = "data/processed/2026-01-05.csv"
    _write(repo / dated, CSV_TEXT)
    _write(
        repo / "scenarios" / "stage1.yaml",
        _scenario_text(input_path=dated, input_sha=_sha256(CSV_TEXT.encode("utf-8"))),
    )
    out = tmp_path / "manifest.json"

    proc = _run(repo, "manifest", "--scenario", "scenarios/stage1.yaml", "--check-pii", "--out", str(out))
    assert proc.returncode == 1
    assert "[pii-iso-date]" in proc.stdout


def test_frozen_manifest_passes_pii_scan_when_clean(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path, "--check-pii")
    assert _load(out)["pii_scan"]["findings"] == 0
    assert _run(repo, "audit", "--manifest", str(out)).returncode == 0


def test_sha256_file_streams_lf_normalization_across_chunk_boundaries(tmp_path: Path) -> None:
    module = _load_module()
    crlf = tmp_path / "crlf.txt"
    lf = tmp_path / "lf.txt"
    crlf.write_bytes(b"alpha\r\nbeta\r\r\ngamma\r")
    lf.write_bytes(b"alpha\nbeta\r\ngamma\r")

    expected = module.sha256_file(lf)
    for chunk_size in (1, 2, 3, 64):
        assert module.sha256_file(crlf, lf_normalized=True, chunk_size=chunk_size) == expected


def test_frozen_tree_sha256_is_recorded_and_audited(repo: Path, tmp_path: Path) -> None:
    out = _manifest(repo, tmp_path)
    manifest = _load(out)
    assert manifest["code"]["frozen_paths"] == ["src"]
    digest = manifest["code"]["frozen_tree_sha256"]
    assert isinstance(digest, str) and len(digest) == 64

    manifest["code"]["frozen_tree_sha256"] = "0" * 64
    _save(out, manifest)
    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[frozen-tree]" in proc.stdout


def test_custom_frozen_paths_via_cli_and_globs(repo: Path, tmp_path: Path) -> None:
    _write(repo / "src" / "pkg" / "workflows" / "run.py", "def run():\n    return 1\n")
    _write(repo / "scripts" / "driver.R", "f <- function(x) x\n")
    _write(repo / "scripts" / "notes.txt", "untracked-like note\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "add workflow and R script")

    out = _manifest(
        repo,
        tmp_path,
        "--frozen-path",
        "src/pkg/workflows",
        "--frozen-path",
        "scripts/*.R",
    )
    manifest = _load(out)
    assert manifest["code"]["frozen_paths"] == ["src/pkg/workflows", "scripts/*.R"]
    assert _run(repo, "audit", "--manifest", str(out)).returncode == 0

    # Unlisted scripts/notes.txt edits do not invalidate frozen_paths
    _write(repo / "scripts" / "notes.txt", "edited note\n")
    assert _run(repo, "audit", "--manifest", str(out)).returncode == 0

    # Editing a glob-matched R script invalidates the freeze
    _write(repo / "scripts" / "driver.R", "f <- function(x) x + 1\n")
    proc = _run(repo, "audit", "--manifest", str(out))
    assert proc.returncode == 1
    assert "[src-dirty]" in proc.stdout
    assert "[frozen-tree]" in proc.stdout


def test_scenario_frozen_paths_without_src_dir(tmp_path: Path) -> None:
    root = tmp_path / "r_repo"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "freeze-test@example.invalid")
    _git(root, "config", "user.name", "freeze-test")
    _git(root, "config", "core.autocrlf", "false")
    _write(root / "R" / "model.R", "rhs <- function(t, x) x\n")
    _write(root / "scripts" / "run.R", "source('R/model.R')\n")
    _write(root / "data" / "processed" / "cal.csv", CSV_TEXT)

    scenario_doc = {
        "scenario_id": "r-only",
        "model_version": "0.2.0",
        "mode": 2,
        "freeze_tag": "v0.2.0",
        "rng_seed": 42,
        "frozen_paths": ["R", "scripts/*.R"],
        "inputs": [
            {
                "dataset_id": "ds_cal_01",
                "path": "data/processed/cal.csv",
                "sha256": _sha256(CSV_TEXT.encode("utf-8")),
                "role": "calibration",
            }
        ],
    }
    _write(root / "scenarios" / "r-only" / "scenario.yaml", yaml.safe_dump(scenario_doc, sort_keys=False))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "initial R freeze")

    out = tmp_path / "r_manifest.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "manifest",
            "--repo",
            str(root),
            "--scenario",
            "scenarios/r-only/scenario.yaml",
            "--out",
            str(out),
        ],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    manifest = _load(out)
    assert manifest["code"]["frozen_paths"] == ["R", "scripts/*.R"]
    assert manifest["code"]["src_tree_sha"] is None
    assert manifest["scenario"]["path"] == "scenarios/r-only/scenario.yaml"

    audit = subprocess.run(
        [sys.executable, str(SCRIPT), "audit", "--repo", str(root), "--manifest", str(out)],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert audit.returncode == 0, audit.stdout + audit.stderr
