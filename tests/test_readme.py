"""The README's quick start must run and pass the check."""
import re
from pathlib import Path

from blockagent import check


def test_quick_start_passes(tmp_path, monkeypatch):
    text = (Path(__file__).parents[1] / "README.md").read_text()
    code = re.search(r"## Quick start\s+```python\n(.*?)```", text, re.S).group(1)
    monkeypatch.chdir(tmp_path)
    scope: dict = {}
    exec(code, scope)
    assert check(scope["b"]).ok
    assert (tmp_path / "preview.png").exists() and (tmp_path / "build.schem").exists()
