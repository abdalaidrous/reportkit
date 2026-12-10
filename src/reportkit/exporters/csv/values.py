from datetime import date, datetime, time
from decimal import Decimal

from ...components.information import KeyValue
from ...components.table import TableCell
from ...components.typography import Heading, RichText, Text
from .exceptions import CsvExportError

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def entry_value(entry, escape_formulas):
    """
    Return the CSV text of one table entry: a plain value, or a TableCell's value or children text.
    """
    content, _column = entry
    if isinstance(content, TableCell):
        if content.children:
            return text_value("\n".join(component_text(child) for child in content.children), escape_formulas)
        content = content.value
    return csv_value(content, escape_formulas)


def csv_value(value, escape_formulas):
    """
    Write a value in a machine-readable form: no thousands separators or currency, ISO dates, plain decimals.
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return text_value(str(value), escape_formulas)


def text_value(text, escape_formulas):
    """
    Prefix text that a spreadsheet would run as a formula with an apostrophe (CSV injection).
    """
    if escape_formulas and text.startswith(FORMULA_PREFIXES):
        return f"'{text}"
    return text


def component_text(component):
    """
    Return the text of a component placed inside a table cell.
    """
    if isinstance(component, (Text, Heading)):
        return component.value
    if isinstance(component, RichText):
        return "".join(span.value for span in component.spans)
    if isinstance(component, KeyValue):
        return f"{component.label}: {'' if component.value is None else component.value}"
    raise CsvExportError(f"{type(component).__name__} cannot be shown inside a CSV cell.")
