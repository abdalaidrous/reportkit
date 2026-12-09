"""
ExcelOptions(auto_filter=, freeze_header=) and the per-table TableStyle / TableBuilder override in the data mode.
"""
import io

import pytest

openpyxl = pytest.importorskip("openpyxl")

import reportkit.exporters.excel  # noqa: E402,F401  (registers the Excel exporter)
from reportkit.builders import TableBuilder  # noqa: E402
from reportkit.components.document import Page, Report  # noqa: E402
from reportkit.components.table import Table, TableColumn, TableRow, TableStyle  # noqa: E402
from reportkit.exporters.excel import ExcelExporter, ExcelExportError, ExcelOptions  # noqa: E402
from reportkit.rendering.context import RenderingContext  # noqa: E402

CONTEXT = RenderingContext(language="ar", direction="rtl")
COLUMNS = [TableColumn(key="name", title="Name"), TableColumn(key="amount", title="Amount", format="number")]
ROWS = [TableRow(values={"name": "a", "amount": 1}), TableRow(values={"name": "b", "amount": 2})]


def table(**table_style):
    """
    Build a small table with the given TableStyle fields.
    """
    return Table(columns=COLUMNS, rows=ROWS, header="Data", table_style=TableStyle(**table_style))


def sheet(component, **options):
    """
    Export one table in the data mode and return its sheet.
    """
    document = Report(title="Excel options", children=[Page(children=[component])])
    data = ExcelExporter().export(document, CONTEXT, ExcelOptions(mode="data", **options))
    return openpyxl.load_workbook(io.BytesIO(data))["Data"]


@pytest.mark.parametrize("streaming", [False, True])
def test_defaults_keep_the_filter_and_the_frozen_header(streaming):
    result = sheet(table(), streaming=streaming)
    assert (result.auto_filter.ref, result.freeze_panes) == ("A1:B3", "A2")


@pytest.mark.parametrize("streaming", [False, True])
def test_options_turn_the_filter_and_the_frozen_header_off(streaming):
    result = sheet(table(), streaming=streaming, auto_filter=False, freeze_header=False)
    assert (result.auto_filter.ref, result.freeze_panes) == (None, None)


def test_options_are_independent():
    result = sheet(table(), auto_filter=False)
    assert (result.auto_filter.ref, result.freeze_panes) == (None, "A2")


def test_table_style_wins_over_the_options():
    assert sheet(table(auto_filter=False, freeze_header=False)).auto_filter.ref is None
    result = sheet(table(auto_filter=True, freeze_header=True), auto_filter=False, freeze_header=False)
    assert (result.auto_filter.ref, result.freeze_panes) == ("A1:B3", "A2")


def test_table_builder_override_survives_a_later_table_style():
    component = TableBuilder().columns(*COLUMNS).rows(ROWS).title("Data").auto_filter(False).table_style(striped=True).build()
    assert (component.table_style.auto_filter, component.table_style.freeze_header, component.table_style.striped) == (False, None, True)
    result = sheet(component)
    assert (result.auto_filter.ref, result.freeze_panes) == (None, "A2")


def test_table_builder_freeze_header_override():
    component = TableBuilder().columns(*COLUMNS).rows(ROWS).title("Data").freeze_header(False).build()
    assert sheet(component).freeze_panes is None


@pytest.mark.parametrize("name", ["auto_filter", "freeze_header"])
def test_options_require_booleans(name):
    with pytest.raises(ExcelExportError, match=name):
        ExcelOptions(**{name: "false"})


@pytest.mark.parametrize("name", ["auto_filter", "freeze_header"])
def test_table_style_requires_booleans_or_none(name):
    with pytest.raises(TypeError, match=name):
        table(**{name: 0})
