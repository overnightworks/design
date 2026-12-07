import json
import re
import subprocess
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


@pytest.fixture
def diagnostics(tmp_path: Path) -> Callable[..., list[str]]:
    """The pyright strict findings of the files written to a temporary directory, as `rule: message` lines.

    With `venv`, the files are checked against that virtual environment's installed packages.
    """

    def check(venv: Path | None = None, **files: str) -> list[str]:
        for name, content in files.items():
            (tmp_path / f"{name}.py").write_text(content, encoding="utf-8")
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
        return [f"{item.get('rule')}: {item['message']}" for item in report["generalDiagnostics"]]

    return check
