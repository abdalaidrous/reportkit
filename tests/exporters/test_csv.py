"""
CsvExporter: tables only, typed machine-readable values, footer totals, spans, formula escaping and streaming targets.
"""
import csv
import io
from datetime import date
from decimal import Decimal

import pytest

from reportkit.builders import ReportBuilder
from reportkit.components.document import Page, Report
from reportkit.components.table import Table, TableCell, TableColumn, TableRow
from reportkit.components.typography import Heading, Text
from reportkit.exporters.csv import CsvExporter, CsvExportError, CsvOptions
from reportkit.exporters.registry import ExporterRegistry

COLUMNS = [
    TableColumn(key="name", title="الاسم"),
    TableColumn(key="amount", title="Amount", subtitle="SAR", format="currency", currency="SAR"),
    TableColumn(key="day", title="Day", format="date"),
]


def report(*tables, title="CSV"):
    """
    Put tables (and a heading that CSV skips) in one page.
    """
    return Report(title=title, children=[Page(children=[Heading(value="Skipped"), *tables])])


def rows(data, **options):
    """
    Export and parse the CSV back into lists.
    """
    content = CsvExporter().export(data, None, CsvOptions(**options) if options else None)
    return list(csv.reader(io.StringIO(content.decode("utf-8-sig"), newline="")))


def test_header_values_and_footer():
    table = Table(
        columns=COLUMNS,
        rows=iter([TableRow(values={"name": "أحمد", "amount": Decimal("1234.50"), "day": date(2026, 1, 2)}), TableRow(values={"name": "b", "amount": None, "day": None})]),
        footer=TableRow(kind="total", values={"name": "Total", "amount": Decimal("1234.50")}),
    )
    assert rows(report(table)) == [
        ["الاسم", "Amount / SAR", "Day"],
        ["أحمد", "1234.50", "2026-01-02"],
        ["b", "", ""],
        ["Total", "1234.50", ""],
    ]


def test_bom_for_excel_and_crlf():
    data = CsvExporter().export(report(Table(columns=COLUMNS[:1], rows=[TableRow(values={"name": "x"})])))
    assert data.startswith(b"\xef\xbb\xbf") and data.endswith(b"x\r\n")


def test_footer_can_be_left_out():
    table = Table(columns=COLUMNS[:1], rows=[TableRow(values={"name": "a"})], footer=TableRow(kind="total", values={"name": "Total"}))
    assert rows(report(table), include_footer=False) == [["الاسم"], ["a"]]


def test_formulas_are_escaped_but_numbers_are_not():
    table = Table(columns=COLUMNS[:2], rows=[TableRow(values={"name": "=HYPERLINK(1)", "amount": -5})])
    assert rows(report(table))[1] == ["'=HYPERLINK(1)", "-5"]
    assert rows(report(table), escape_formulas=False)[1] == ["=HYPERLINK(1)", "-5"]


def test_cells_with_children_and_spans():
    table = Table(columns=COLUMNS, rows=[
        TableRow(cells=[TableCell(children=[Text(value="a"), Text(value="b")]), TableCell(value=3, colspan=2)]),
        TableRow(cells=[TableCell(value="x", rowspan=2), TableCell(value=1), TableCell(value=2)]),
        TableRow(cells=[TableCell(value=4), TableCell(value=5)]),
    ])
    assert rows(report(table))[1:] == [["a\nb", "3", ""], ["x", "1", "2"], ["", "4", "5"]]


def test_several_tables_are_separated_by_an_empty_line():
    first = Table(columns=COLUMNS[:1], rows=[TableRow(values={"name": "a"})])
    second = Table(columns=COLUMNS[2:], rows=[TableRow(values={"day": date(2026, 3, 4)})])
    assert rows(report(first, second)) == [["الاسم"], ["a"], [], ["Day"], ["2026-03-04"]]


def test_delimiter_and_encoding():
    table = Table(columns=COLUMNS[:2], rows=[TableRow(values={"name": "a", "amount": 1})])
    data = CsvExporter().export(report(table), None, CsvOptions(delimiter=";", encoding="utf-8"))
    assert data == "الاسم;Amount / SAR\r\na;1\r\n".encode("utf-8")


def test_export_to_path_and_open_stream(tmp_path):
    document = report(Table(columns=COLUMNS[:1], rows=[TableRow(values={"name": "a"})]))
    path = tmp_path / "out.csv"
    CsvExporter().export_to(document, path)
    stream = io.BytesIO()
    CsvExporter().export_to(document, stream)
    assert not stream.closed and stream.getvalue() == path.read_bytes()


def test_builder_and_registry():
    assert ExporterRegistry.get("csv") is CsvExporter
    data = ReportBuilder("Built").table(COLUMNS[:1], [{"name": "a"}]).export("csv")
    assert data.decode("utf-8-sig").splitlines() == ["الاسم", "a"]


@pytest.mark.parametrize("options", [{"delimiter": ""}, {"delimiter": '"'}, {"encoding": "nope"}, {"include_footer": "no"}])
def test_invalid_options(options):
    with pytest.raises(CsvExportError):
        CsvOptions(**options)


def test_report_without_tables():
    with pytest.raises(CsvExportError):
        CsvExporter().export(Report(title="Empty", children=[Page(children=[Heading(value="x")])]))
