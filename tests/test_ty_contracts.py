"""Checker diagnostics and coverage are engineering evidence, not research admission."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from warden_ops.verification import TYPECHECK_ROOTS, clean_test_environment, typecheck_source

ROOT = Path(__file__).resolve().parents[1]
INDEXED = re.compile(r"INFO Indexed ([1-9][0-9]*) file\(s\)")


def check_program(tmp_path: Path, program: str) -> subprocess.CompletedProcess[str]:
    (tmp_path / "case.py").write_text(program)
    (tmp_path / "ty.toml").write_text(
        "[analysis]\nrespect-type-ignore-comments = false\n"
        '[rules]\nblanket-ignore-comment = "error"\n'
    )
    env, _ = clean_test_environment(os.environ)
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "ty",
            "check",
            "--project",
            str(tmp_path),
            "--config-file",
            str(tmp_path / "ty.toml"),
            "--python",
            sys.executable,
            "--output-format",
            "concise",
            "--color",
            "never",
            "-v",
            str(tmp_path),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


@pytest.mark.parametrize(
    ("program", "diagnostic"),
    [
        ("def f(x: int) -> int:\n    return x\nf('wrong')\n", "invalid-argument-type"),
        ("def f() -> int:\n    return 'wrong'\n", "invalid-explicit-return"),
        ("def f(x: int | None) -> int:\n    return x + 1\n", "unsupported-operator"),
        ("value: int = 'wrong'\n", "invalid-assignment"),
        ("class A:\n    pass\nA().missing()\n", "missing-attribute"),
        (
            "from typing import Protocol\n"
            "class P(Protocol):\n    def load(self, symbol: str) -> int: ...\n"
            "class Wrong:\n    def load(self, symbol: int) -> str: return 'bad'\n"
            "def use(p: P) -> None: pass\nuse(Wrong())\n",
            "invalid-argument-type",
        ),
        (
            "from dataclasses import dataclass\n@dataclass\nclass Row:\n    count: int\n"
            "Row('wrong')\n",
            "invalid-argument-type",
        ),
        (
            "from typing import TypedDict\nclass Row(TypedDict):\n    count: int\n"
            "Row(count='wrong')\n",
            "invalid-argument-type",
        ),
        (
            "from pydantic import BaseModel\nclass Row(BaseModel):\n    count: int\n"
            "row = Row(count=1)\nrow.count = 'wrong'\n",
            "invalid-assignment",
        ),
        ("def unannotated():\n    return 1 + 'wrong'\n", "unsupported-operator"),
        ("value: int = 'wrong'  # type: ignore\n", "invalid-assignment"),
        ("value: int = 'wrong'  # ty: ignore\n", "blanket-ignore-comment"),
    ],
)
def test_unsafe_contracts_are_checked(tmp_path: Path, program: str, diagnostic: str) -> None:
    result = check_program(tmp_path, program)
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert f"error[{diagnostic}]" in output, output
    assert INDEXED.search(output), output


def test_pydantic_permissive_constructor_still_requires_runtime_validation(tmp_path: Path) -> None:
    from pydantic import BaseModel, ValidationError

    class Row(BaseModel):
        count: int

    result = check_program(
        tmp_path,
        "from pydantic import BaseModel\n"
        "class Row(BaseModel):\n    count: int\nRow(count='wrong')\n",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert INDEXED.search(result.stdout + result.stderr)
    with pytest.raises(ValidationError):
        Row.model_validate({"count": "wrong"})


def test_unannotated_call_limitation_is_explicit(tmp_path: Path) -> None:
    result = check_program(
        tmp_path,
        "def identity(value):\n    return value\n"
        "def needs_int(value: int) -> None: pass\nneeds_int(identity('wrong'))\n",
    )
    # ty checks bodies but does not impose strict annotation/call requirements.
    assert result.returncode == 0, result.stdout + result.stderr
    assert INDEXED.search(result.stdout + result.stderr)


def test_native_gate_rejects_empty_and_narrowed_scope(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="scope is empty"):
        typecheck_source(Path(sys.executable), tmp_path, dict(os.environ))
    source = tmp_path / "src"
    source.mkdir()
    (source / "case.py").write_text("value: int = 1\n")
    (tmp_path / "ty.toml").write_text('[src]\nexclude = ["src/**"]\n')
    with pytest.raises(ValueError, match="indexed scope differs"):
        typecheck_source(Path(sys.executable), tmp_path, dict(os.environ))


def test_native_gate_executes_and_rejects_real_errors(tmp_path: Path) -> None:
    source = tmp_path / "src"
    source.mkdir()
    case = source / "case.py"
    case.write_text("value: int = 'wrong'\n")
    with pytest.raises(ValueError, match="invalid-assignment"):
        typecheck_source(Path(sys.executable), tmp_path, dict(os.environ))
    case.write_text("value: int = 1\n")
    env = {**os.environ, "TY_CONFIG_FILE": "/missing/untrusted-ty.toml"}
    checked = typecheck_source(Path(sys.executable), tmp_path, env)
    assert checked["checked_files"] == 1
    assert checked["version"] == "ty 1.0.0"
    assert len(checked["scope_sha256"]) == 64


def test_scope_covers_every_git_owned_python_file() -> None:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["ty"]
    assert config["src"]["include"] == list(TYPECHECK_ROOTS)
    assert not config["src"].get("exclude")
    assert config["analysis"]["respect-type-ignore-comments"] is False
    assert config["rules"]["blanket-ignore-comment"] == "error"
    # Git metadata only: do not discover data or sealed directories.
    tracked = (
        subprocess.check_output(
            ["git", "ls-files", "-z", "--", "*.py", "*.pyi"],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    assert any(tracked)
    assert all(name.split("/")[0] in TYPECHECK_ROOTS for name in tracked if name)
