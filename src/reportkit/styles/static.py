from pathlib import Path

HTML_STATIC_DIR = Path(__file__).resolve().parent.parent / "exporters" / "html" / "static"
"""
Directory of the HTML stylesheets (tokens.css and the rest).

It lives here, in a module with no exporter imports, so styles and rendering can read the design
tokens without importing the HTML exporter package (which imports every HTML renderer and would
create an import cycle back into rendering).
"""
