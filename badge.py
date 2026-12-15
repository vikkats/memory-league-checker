"""Write a local GitHub status snapshot. No case data is used in the SVG."""
import os
from pathlib import Path
import tempfile

COLORS = {"Passing": "#8ce4c6", "Failing": "#ffac94", "Invalid": "#ffd98e", "Pending": "#c4b0ff"}
MARK = '<!-- Memory League Checker v1 -->'


def svg(status):
    color = COLORS[status]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="270" height="28" viewBox="0 0 270 28" role="img" aria-label="Memory League Checker: {status}">
{MARK}
<title>Memory League Checker: {status}</title>
<rect width="270" height="28" rx="6" fill="#222135"/>
<path fill="{color}" d="M194 0h70q6 0 6 6v16q0 6-6 6h-70Z"/>
<path d="M9 18V9l7 6 7-6v9M9 14l7 6 7-6" fill="none" stroke="#c7acff" stroke-width="1.6"/>
<circle cx="16" cy="8" r="1.6" fill="#8ce4c6"/>
<g font-family="Verdana,Arial,sans-serif" font-size="12" text-anchor="middle">
<text x="109" y="18.5" fill="#f3edff">Memory League Checker</text>
<text x="232" y="18.5" font-weight="bold" fill="#211933">{status}</text>
</g></svg>
'''


def write_badge(status, source):
    dest = Path("memory-league.svg")
    if dest.is_symlink() or dest.resolve() == Path(source).resolve():
        raise ValueError("unsafe badge destination")
    if dest.exists():
        if not dest.is_file() or dest.stat().st_size > 4096 or MARK not in dest.read_text(encoding="utf-8"):
            raise ValueError("refusing to overwrite an unrelated file")
    handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=".", delete=False)
    try:
        with handle:
            handle.write(svg(status))
        os.replace(handle.name, dest)
    finally:
        Path(handle.name).unlink(missing_ok=True)
