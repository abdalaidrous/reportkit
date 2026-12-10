"""
Every exporter entry module imports cleanly in a fresh interpreter, so import order in the test run cannot hide a cycle.
"""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "src"
MODULES = [
    ("reportkit.styles.tokens", None),
    ("reportkit.rendering.chart", None),
    ("reportkit.exporters.html", None),
    ("reportkit.exporters.pdf", None),
    ("reportkit.exporters.excel", None),
    ("reportkit.exporters.excel.workbook", "openpyxl"),
    ("reportkit.exporters.word", None),
    ("reportkit.exporters.csv", None),
    ("reportkit.exporters.word.document", "docx"),
    ("reportkit.builders", None),
]


def run(code):
    """
    Run Python code in a new interpreter that imports reportkit from this checkout.
    """
    environment = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(SOURCE), os.environ.get("PYTHONPATH")]))}
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=environment)


@pytest.mark.parametrize(("module", "requires"), MODULES)
def test_module_imports_in_a_fresh_interpreter(module, requires):
    if requires and importlib.util.find_spec(requires) is None:
        pytest.skip(f"{requires} is not installed")

    result = run(f"import {module}")
    assert result.returncode == 0, result.stderr


def test_tokens_load_without_the_html_exporter():
    code = "import sys; from reportkit.styles.tokens import token; token('--rk-color-text'); print('reportkit.exporters.html' in sys.modules)"
    result = run(code)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "False"
