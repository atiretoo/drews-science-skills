"""Tests for the dss CLI, symbol coverage/export, and domain-skills checks."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path
from typing import List

import pytest
import yaml

from drews_science_skills import __version__, cli


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _sample_model_doc() -> dict:
    return {
        "model_id": "triad-demo",
        "version": "0.2.0",
        "states": [
            {
                "symbol": "x_1",
                "description": "depot amount",
                "units": "mg",
                "diagram_page": "overview",
            },
            {
                "symbol": "x_2",
                "description": "central concentration ratio",
                "units": "[-]",
                "default": 0.0,
                "diagram_page": "central",
            },
        ],
        "inputs": [
            {
                "symbol": "u_1",
                "description": "dosing rate",
                "units": "mg/d",
                "kind": "forcing",
            }
        ],
        "parameters": [
            {
                "symbol": "k_1",
                "description": "transfer rate",
                "units": "1/d",
                "default": 0.25,
            },
            {
                "symbol": "n_comp",
                "description": "compartment count",
                "units": "[-]",
                "kind": "structural",
                "default": 2,
            },
        ],
        "submodels": [
            {
                "id": "driver_u1",
                "boundary_role": "driver",
                "code_ref": "src/model.py::drive",
            },
            {
                "id": "rhs_sys",
                "boundary_role": "ode_rhs",
                "code_ref": "src/model.py::rhs",
            },
        ],
    }


def _run_dss(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "drews_science_skills.cli", *args],
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


# ---------------------------------------------------------------- unified CLI


def test_cli_version_and_help():
    proc_ver = _run_dss("--version")
    assert proc_ver.returncode == 0
    assert __version__ in proc_ver.stdout

    proc_help = _run_dss("--help")
    assert proc_help.returncode == 0
    for cmd in (
        "verify-freeze",
        "extract-narrative",
        "check-symbols",
        "export-symbols",
        "check-domain-skills",
        "extract-comments",
    ):
        assert cmd in proc_help.stdout

    assert cli.main([]) == 2
    assert cli.main(["not-a-command"]) == 2


def test_cli_forwards_subcommand_help():
    for cmd in (
        "verify-freeze",
        "extract-narrative",
        "check-symbols",
        "export-symbols",
        "check-domain-skills",
        "extract-comments",
    ):
        proc = _run_dss(cmd, "--help")
        assert proc.returncode == 0, proc.stderr


# ---------------------------------------------------------------- check-symbols & export-symbols


def test_check_symbols_validates_schema_and_py_states(tmp_path: Path):
    model_doc = _write(tmp_path / "model_doc.yaml", yaml.safe_dump(_sample_model_doc(), sort_keys=False))
    _write(
        tmp_path / "src" / "states.py",
        (
            "raise SystemExit(99)  # ast-only check must not execute\n"
            "STATE_TUPLE = ('x_1', 'x_2')\n"
            "STATE_LIST = ['x_1', 'x_2']\n"
            "STATE_DICT = {'x_1': 0, 'x_2': 1}\n"
        ),
    )

    for sym in ("STATE_TUPLE", "STATE_LIST", "STATE_DICT"):
        proc = _run_dss("check-symbols", "--model-doc", str(model_doc), "--py-states", f"src/states.py::{sym}")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "2/2 states covered" in proc.stdout


def test_check_symbols_parses_r_states_without_r_runtime(tmp_path: Path):
    model_doc = _write(tmp_path / "model_doc.yaml", yaml.safe_dump(_sample_model_doc(), sort_keys=False))
    _write(
        tmp_path / "R" / "triad.R",
        (
            "# leading comment\n"
            "triad_state_names <- function() {\n"
            "  # vector with comments and mixed quotes\n"
            "  c(\n"
            "    'x_1', # depot\n"
            '    "x_2"  # central\n'
            "  )\n"
            "}\n"
            'DIRECT_VEC = c("x_1", "x_2")\n'
            'NAMED_VEC <- c(x_1 = 0.0, x_2 = 0.0)\n'
        ),
    )

    for sym in ("triad_state_names", "DIRECT_VEC", "NAMED_VEC"):
        proc = _run_dss("check-symbols", "--model-doc", str(model_doc), "--r-states", f"R/triad.R::{sym}")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "2/2 states covered" in proc.stdout


def test_check_symbols_detects_missing_or_extra_states_and_bad_schema(tmp_path: Path):
    doc = _sample_model_doc()
    model_doc = _write(tmp_path / "model_doc.yaml", yaml.safe_dump(doc, sort_keys=False))
    _write(tmp_path / "src" / "states.py", "STATES = ('x_1', 'x_3')\n")

    proc_cov = _run_dss("check-symbols", "--model-doc", str(model_doc), "--py-states", "src/states.py::STATES")
    assert proc_cov.returncode == 1
    assert "x_3" in proc_cov.stdout
    assert "x_2" in proc_cov.stdout

    bad_doc = _sample_model_doc()
    bad_doc["parameters"][0]["units"] = ""
    bad_doc["submodels"][0]["boundary_role"] = "helper"
    bad_path = _write(tmp_path / "bad_doc.yaml", yaml.safe_dump(bad_doc, sort_keys=False))

    proc_bad = _run_dss("check-symbols", "--model-doc", str(bad_path))
    assert proc_bad.returncode == 1
    assert "units" in proc_bad.stdout
    assert "helper" in proc_bad.stdout


def test_export_symbols_generates_and_checks_csv(tmp_path: Path):
    model_doc = _write(tmp_path / "model_doc.yaml", yaml.safe_dump(_sample_model_doc(), sort_keys=False))
    csv_out = tmp_path / "src" / "config" / "model_symbols.csv"

    proc_missing = _run_dss("export-symbols", "--model-doc", str(model_doc), "--out", str(csv_out), "--check")
    assert proc_missing.returncode == 1

    proc_write = _run_dss("export-symbols", "--model-doc", str(model_doc), "--out", str(csv_out))
    assert proc_write.returncode == 0, proc_write.stdout + proc_write.stderr
    assert csv_out.is_file()

    with csv_out.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert [r["symbol"] for r in rows] == ["x_1", "x_2", "u_1", "k_1", "n_comp"]
    assert rows[0]["category"] == "state"
    assert rows[1]["units"] == "[-]"
    assert rows[1]["default"] == "0.0"
    assert rows[2]["kind"] == "forcing"
    assert rows[4]["kind"] == "structural"

    proc_check = _run_dss("export-symbols", "--model-doc", str(model_doc), "--out", str(csv_out), "--check")
    assert proc_check.returncode == 0, proc_check.stdout

    # Drift detection without overwriting
    original = csv_out.read_text(encoding="utf-8")
    drifted = original.replace("transfer rate", "stale rate")
    csv_out.write_text(drifted, encoding="utf-8")
    proc_drift = _run_dss("export-symbols", "--model-doc", str(model_doc), "--out", str(csv_out), "--check")
    assert proc_drift.returncode == 1
    assert csv_out.read_text(encoding="utf-8") == drifted


# ---------------------------------------------------------------- check-domain-skills


def _make_skill(base: Path, name: str) -> None:
    _write(base / name / "SKILL.md", f"# {name}\n")


def test_check_domain_skills_missing_and_promote_with_licenses(tmp_path: Path):
    project = tmp_path / "proj"
    user_dir = tmp_path / "user-skills"
    manifest = _write(tmp_path / "skills.yaml", yaml.safe_dump(["tellurium", "sympy"]))

    _make_skill(project / ".agents" / "skills", "tellurium")
    _make_skill(project / "skills", "sympy")
    _write(project / ".licenses" / "tellurium-LICENSE.txt", "MIT\n")
    _write(project / ".licenses" / "sympy-NOTICE.md", "BSD\n")
    _write(project / ".licenses" / "unrelated-LICENSE.txt", "Apache\n")

    # Missing without --promote -> exit 1
    proc_missing = _run_dss(
        "check-domain-skills",
        "--from-project",
        str(project),
        "--user-skills-dir",
        str(user_dir),
        "--manifest",
        str(manifest),
    )
    assert proc_missing.returncode == 1
    assert "MISSING tellurium" in proc_missing.stdout

    # Dry-run promote does not write files
    proc_dry = _run_dss(
        "check-domain-skills",
        "--from-project",
        str(project),
        "--user-skills-dir",
        str(user_dir),
        "--manifest",
        str(manifest),
        "--promote",
        "--dry-run",
    )
    assert proc_dry.returncode == 0, proc_dry.stdout + proc_dry.stderr
    assert not (user_dir / "tellurium").exists()

    # Promote copies skills + matching .licenses only
    proc_promote = _run_dss(
        "check-domain-skills",
        "--from-project",
        str(project),
        "--user-skills-dir",
        str(user_dir),
        "--manifest",
        str(manifest),
        "--promote",
    )
    assert proc_promote.returncode == 0, proc_promote.stdout + proc_promote.stderr
    assert (user_dir / "tellurium" / "SKILL.md").is_file()
    assert (user_dir / "sympy" / "SKILL.md").is_file()
    assert (user_dir / ".licenses" / "tellurium-LICENSE.txt").is_file()
    assert (user_dir / ".licenses" / "sympy-NOTICE.md").is_file()
    assert not (user_dir / ".licenses" / "unrelated-LICENSE.txt").exists()

    # Subsequent check passes
    proc_ok = _run_dss(
        "check-domain-skills",
        "--user-skills-dir",
        str(user_dir),
        "--manifest",
        str(manifest),
    )
    assert proc_ok.returncode == 0
    assert "2/2 required skill(s) present" in proc_ok.stdout


def test_check_domain_skills_default_list_requires_all_seven(tmp_path: Path):
    user_dir = tmp_path / "user-skills"
    _make_skill(user_dir, "tellurium")
    proc = _run_dss("check-domain-skills", "--user-skills-dir", str(user_dir))
    assert proc.returncode == 1
    assert "6/7 required skill(s) missing" in proc.stdout


def test_check_domain_skills_reads_repo_manifest_and_install_hints(tmp_path: Path):
    repo_root = Path(__file__).resolve().parents[1]
    manifest = repo_root / "adapters" / "domain-skills-manifest.yaml"
    user_dir = tmp_path / "user-skills"
    _make_skill(user_dir, "tellurium")

    proc = _run_dss(
        "check-domain-skills",
        "--user-skills-dir",
        str(user_dir),
        "--manifest",
        str(manifest),
    )
    assert proc.returncode == 1
    assert "bio-reporting-quarto-reports" not in proc.stdout
    assert "6/7 required skill(s) missing" in proc.stdout
    assert "MISSING quarto-authoring (install: npx skills add posit-dev/skills --skill quarto-authoring)" in proc.stdout
