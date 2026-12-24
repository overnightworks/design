import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

REPOSITORY = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def font_files() -> set[str]:
    return {
        f"{family}-{subset}-{weight}-normal.woff2"
        for family, weights in (("oswald", (400, 700)), ("open-sans", (400, 600)))
        for weight in weights
        for subset in ("latin", "latin-ext")
    }


@pytest.fixture(scope="session")
def licences() -> set[str]:
    return {"oswald-LICENSE.txt", "open-sans-LICENSE.txt"}


@pytest.fixture(scope="session")
def stylesheet_urls() -> Callable[[Path], list[str]]:
    """The url('...') targets a stylesheet names, in file order."""

    def urls(stylesheet: Path) -> list[str]:
        return re.findall(r"url\('([^']+)'\)", stylesheet.read_text())

    return urls


type Finding = tuple[str, int, str]
"""What a type checker reports: the file without `.py`, the line and `rule: message`."""


@pytest.fixture
def sources(tmp_path: Path) -> Callable[[dict[str, str]], None]:
    """Writes each file the type checkers read, by module name, into the temporary directory."""

    def write(files: dict[str, str]) -> None:
        for name, content in files.items():
            (tmp_path / f"{name}.py").write_text(content, encoding="utf-8")

    return write


@pytest.fixture
def diagnostics(tmp_path: Path, sources: Callable[[dict[str, str]], None]) -> Callable[..., list[Finding]]:
    """The pyright strict findings of the files written to a temporary directory.

    With `venv`, the files are checked against that virtual environment's installed packages.
    """

    def check(venv: Path | None = None, **files: str) -> list[Finding]:
        sources(files)
        settings = {"typeCheckingMode": "strict", "pythonVersion": "3.14"}
        if venv is not None:
            settings |= {"venvPath": str(venv.parent), "venv": venv.name}
        (tmp_path / "pyrightconfig.json").write_text(json.dumps(settings), encoding="utf-8")
        result = subprocess.run(
            ["pnpm", "exec", "pyright", "--outputjson", "--project", str(tmp_path)],
            cwd=REPOSITORY,
            capture_output=True,
            text=True,
            check=False,
        )
        report = json.loads(result.stdout)
        return [
            (Path(item["file"]).stem, item["range"]["start"]["line"] + 1, f"{item.get('rule')}: {item['message']}")
            for item in report["generalDiagnostics"]
        ]

    return check


@pytest.fixture
def mypy_diagnostics(tmp_path: Path, sources: Callable[[dict[str, str]], None]) -> Callable[..., list[Finding]]:
    """The mypy errors of the files written to a temporary directory, checked with `--strict` unless `strict` is off."""

    def check(*, strict: bool = True, **files: str) -> list[Finding]:
        sources(files)
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "mypy",
                *(["--strict"] if strict else []),
                "--config-file",
                os.devnull,
                "--cache-dir",
                str(tmp_path / ".mypy_cache"),
                "--output",
                "json",
                *(f"{name}.py" for name in files),
            ],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode in (0, 1), result.stdout + result.stderr
        # One JSON object per line; a run without findings writes an empty line.
        report = [json.loads(line) for line in result.stdout.splitlines() if line]
        return [
            (Path(item["file"]).stem, item["line"], f"{item['code']}: {item['message']}")
            for item in report
            if item["severity"] == "error"
        ]

    return check
