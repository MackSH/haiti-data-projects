"""Small helpers shared by the two Excel workbooks."""
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

NAVY = "2B1B4E"
TITLE = Font(bold=True, size=16, color=NAVY)
HEAD = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor=NAVY)
INPUT_FILL = PatternFill("solid", fgColor="FFF2B3")
LINE = Border(bottom=Side(style="thin", color="DDDDDD"))
WRAP = Alignment(wrap_text=True, vertical="top")


def title(ws, text, note=""):
    ws["A1"], ws["A1"].font = text, TITLE
    ws["A2"], ws["A2"].font = note, Font(italic=True, color="666666")
    ws.sheet_view.showGridLines = False


def table(ws, row, headers, rows, formats=None, widths=None):
    """Writes a header at `row` and the rows below it. Returns the last row used."""
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row, c, h)
        cell.font, cell.fill, cell.alignment = HEAD, HEAD_FILL, Alignment(wrap_text=True, vertical="center")
    for r, line in enumerate(rows, row + 1):
        for c, v in enumerate(line, 1):
            cell = ws.cell(r, c, v)
            cell.border = LINE
            if formats and formats[c - 1]:
                cell.number_format = formats[c - 1]
    for i, w in enumerate(widths or []):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = ws.cell(row + 1, 1)
    return row + len(rows)


def printable(wb):
    """Each sheet prints one page wide, in landscape."""
    for ws in wb:
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True


def fr(v):
    """French decimals and thousands, for text inside cells."""
    return f"{v:,}".replace(",", "\u202f").replace(".", ",")


def chart(ws, anchor, kind, name, col, first, last, cat_col=1, horizontal=False, width=18, height=8):
    c = LineChart() if kind == "line" else BarChart()
    if kind == "bar" and horizontal:
        c.type = "bar"
        c.x_axis.scaling.orientation = "maxMin"
    c.title, c.width, c.height, c.legend = name, width, height, None
    c.add_data(Reference(ws, min_col=col, min_row=first - 1, max_row=last), titles_from_data=True)
    c.set_categories(Reference(ws, min_col=cat_col, min_row=first, max_row=last))
    c.x_axis.delete = c.y_axis.delete = False
    for serie in c.series:
        serie.smooth = False
        if kind == "line":
            serie.graphicalProperties.line.solidFill = "6D3FC0"
        else:
            serie.graphicalProperties.solidFill = "6D3FC0"
    ws.add_chart(c, anchor)


def recommendations(ws, row, items):
    for c, h in enumerate(["Constat", "Recommandation", "Comment mesurer"], 1):
        cell = ws.cell(row, c, h)
        cell.font, cell.fill = HEAD, HEAD_FILL
    for r, line in enumerate(items, row + 1):
        for c, v in enumerate(line, 1):
            cell = ws.cell(r, c, v)
            cell.alignment, cell.border = WRAP, LINE
    for col, w in zip("ABC", (48, 60, 40)):
        ws.column_dimensions[col].width = w
