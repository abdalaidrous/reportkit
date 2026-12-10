import csv
import io
from dataclasses import dataclass
from pathlib import Path

from ...components.document import Report
from ...components.table import Table
from ...rendering.table import get_entries, header_text, place_cells
from ...validators.table.table import TableValidator
from ..base import BaseExporter
from .exceptions import CsvExportError
from .values import entry_value


@dataclass(frozen=True, kw_only=True)
class CsvOptions:
    """
    Choose how the CSV is written. utf-8-sig adds a BOM so Excel reads Arabic text correctly.
    """

    delimiter: str = ","
    encoding: str = "utf-8-sig"
    include_footer: bool = True  # Write each table's footer (totals) row after its data rows.
    escape_formulas: bool = True  # Prefix text starting with = + - @ so spreadsheets do not run it.

    def __post_init__(self):
        """
        Reject invalid options before anything is written.
        """
        if not isinstance(self.delimiter, str) or len(self.delimiter) != 1 or self.delimiter in '"\r\n':
            raise CsvExportError(f"delimiter must be one character other than a quote or a line break, got {self.delimiter!r}.")
        try:
            "".encode(self.encoding)
        except (LookupError, TypeError):
            raise CsvExportError(f"Unknown encoding {self.encoding!r}.") from None
        for name in ("include_footer", "escape_formulas"):
            if not isinstance(getattr(self, name), bool):
                raise CsvExportError(f"{name} must be a boolean, got {getattr(self, name)!r}.")


class CsvExporter(BaseExporter):
    """
    Export the report's tables to CSV: one header row per table, then its rows. Texts outside tables are skipped and
    several tables are separated by an empty line. Rows are streamed, never loaded in memory.
    """

    def export(self, document, context=None, options=None) -> bytes:
        """
        Return the CSV bytes.
        """
        buffer = io.BytesIO()
        self.export_to(document, buffer, context, options)
        return buffer.getvalue()

    def export_to(self, document, target, context=None, options=None):
        """
        Write the CSV to a file path or a binary stream; a stream is left open.
        """
        if not isinstance(document, Report):
            raise TypeError("CSV export requires a Report component.")
        options = options if options is not None else CsvOptions()
        tables = list(find_tables(document))
        if not tables:
            raise CsvExportError("CSV export needs at least one table in the report.")

        if hasattr(target, "write"):
            stream = io.TextIOWrapper(target, encoding=options.encoding, newline="")
            try:
                self.write(tables, stream, options)
            finally:
                stream.flush()
                stream.detach()
        else:
            with Path(target).open("w", encoding=options.encoding, newline="") as stream:
                self.write(tables, stream, options)

    def write(self, tables, stream, options):
        """
        Write every table, separated by an empty line.
        """
        writer = csv.writer(stream, delimiter=options.delimiter, lineterminator="\r\n")
        for index, table in enumerate(tables):
            if index:
                writer.writerow([])
            self.write_table(table, writer, options)

    def write_table(self, table, writer, options):
        """
        Write one table's header, rows and optional footer; spanned positions stay empty.
        """
        writer.writerow([header_text(column, " / ") for column in table.columns])
        occupied = set()
        for row_number, table_row in enumerate(table.rows, start=2):
            TableValidator.validate_row(table_row)
            writer.writerow(self.row(table, table_row, row_number, occupied, options))
        if options.include_footer and table.footer:
            writer.writerow(self.row(table, table.footer, 0, set(), options))

    @staticmethod
    def row(table, table_row, row_number, occupied, options):
        """
        Lay one row out on the table's columns.
        """
        placed = {column: entry_value(entry, options.escape_formulas) for column, entry, colspan, rowspan in place_cells(get_entries(table, table_row), 1, row_number, occupied)}
        return [placed.get(column, "") for column in range(1, len(table.columns) + 1)]


def find_tables(component):
    """
    Yield the tables of the document in order without touching their rows.
    """
    if isinstance(component, Table):
        yield component
        return
    for child in getattr(component, "children", []) or []:
        yield from find_tables(child)
