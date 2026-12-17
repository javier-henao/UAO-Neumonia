"""Genera el informe final Word de UAO Neumonía con branding UAO.

Lee el contenido desde ``docs/INFORME_FINAL_UAO_NEUMONIA.md``, usa la portada
institucional generada por ``scripts/build_informe_cover.py`` y aplica los
estilos del informe (A4, Arial 11, tablas, figuras, código y TOC automático).
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.document import Document as DocumentType
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH,
    WD_LINE_SPACING,
    WD_TAB_ALIGNMENT,
    WD_TAB_LEADER,
)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image as PILImage

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "INFORME_FINAL_UAO_NEUMONIA.md"
OUT = ROOT / "docs" / "INFORME_FINAL_UAO_NEUMONIA.docx"
COVER = ROOT / "docs" / "figures" / "informe" / "cover_informe.jpg"

BRAND = RGBColor(0x8A, 0x14, 0x28)
ACCENT = RGBColor(0xFF, 0x05, 0x1E)
INK = RGBColor(0x2B, 0x23, 0x20)
MUTED = RGBColor(0x6E, 0x5A, 0x55)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

BRAND_HEX = "8A1428"
ACCENT_HEX = "FF051E"
LINE_HEX = "E4CFC5"
SOFT_HEX = "FBF5EC"
PALE_HEX = "F3E4D8"

CONTENT_WIDTH_CM = 16.0
MAX_IMAGE_HEIGHT_CM = 21.5


def set_cell_shading(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), hex_color)
    tc_pr.append(shading)


def set_cell_margins(
    cell, top: int = 40, bottom: int = 40, left: int = 70, right: int = 70
) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    margins = OxmlElement("w:tcMar")
    for tag, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{tag}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        margins.append(node)
    tc_pr.append(margins)


def set_table_borders(table, color: str = LINE_HEX, size: int = 4) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = OxmlElement(f"w:{edge}")
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), str(size))
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), color)
        borders.append(node)
    tbl_pr.append(borders)


def set_table_width(table, width_cm: float = CONTENT_WIDTH_CM) -> None:
    tbl_pr = table._tbl.tblPr
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), str(int(width_cm / 2.54 * 1440)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_w)


def set_repeat_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def set_row_cant_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def _field_run(paragraph, element):
    run = paragraph.add_run()
    run._r.append(element)
    return run


def add_field(paragraph, instruction: str, placeholder: str = "1") -> None:
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin.set(qn("w:dirty"), "true")
    _field_run(paragraph, begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    _field_run(paragraph, instr)

    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    _field_run(paragraph, separate)

    text = OxmlElement("w:t")
    text.text = placeholder
    _field_run(paragraph, text)

    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    _field_run(paragraph, end)


def add_toc(paragraph) -> None:
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin.set(qn("w:dirty"), "true")
    _field_run(paragraph, begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-2" \\z \\u '
    _field_run(paragraph, instr)

    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    _field_run(paragraph, separate)

    placeholder = OxmlElement("w:t")
    placeholder.text = "Índice: pulsa F9 o actualiza campos en Word para generarlo."
    _field_run(paragraph, placeholder)

    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    _field_run(paragraph, end)


def set_update_fields(document: DocumentType) -> None:
    settings = document.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


def set_run_font(run, name: str = "Arial", size: float | None = None) -> None:
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)


def add_inline(
    paragraph,
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    size: float | None = None,
    color: RGBColor | None = None,
) -> None:
    pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    position = 0
    for match in pattern.finditer(text):
        if match.start() > position:
            _add_run(paragraph, text[position : match.start()], bold, italic, size, color)
        token = match.group(0)
        if token.startswith("**"):
            _add_run(paragraph, token[2:-2], True, italic, size, color)
        elif token.startswith("`"):
            _add_run(paragraph, token[1:-1], bold, italic, size, color, code=True)
        else:
            _add_run(paragraph, token[1:-1], bold, True, size, color)
        position = match.end()
    if position < len(text):
        _add_run(paragraph, text[position:], bold, italic, size, color)


def _add_run(
    paragraph,
    text: str,
    bold: bool,
    italic: bool,
    size: float | None,
    color: RGBColor | None,
    *,
    code: bool = False,
) -> None:
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    set_run_font(run, "Consolas" if code else "Arial", size)
    if code and color is None:
        run.font.color.rgb = BRAND
    elif color is not None:
        run.font.color.rgb = color


def add_paragraph_border(
    paragraph, edge: str = "bottom", color: str = LINE_HEX, size: int = 6, space: int = 4
) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    borders = p_pr.find(qn("w:pBdr"))
    if borders is None:
        borders = OxmlElement("w:pBdr")
        p_pr.append(borders)
    node = OxmlElement(f"w:{edge}")
    node.set(qn("w:val"), "single")
    node.set(qn("w:sz"), str(size))
    node.set(qn("w:space"), str(space))
    node.set(qn("w:color"), color)
    borders.append(node)


def configure_styles(document: DocumentType) -> None:
    styles = document.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    normal.font.color.rgb = INK
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.space_before = Pt(0)
    normal.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Arial")

    for name, size, color, before, after in (
        ("Heading 1", 18, BRAND, 16, 7),
        ("Heading 2", 13, INK, 12, 5),
        ("Heading 3", 11.5, BRAND, 9, 4),
    ):
        style = styles[name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.line_spacing = 1.15

    caption = styles.add_style("UAO Informe Caption", WD_STYLE_TYPE.PARAGRAPH)
    caption.font.name = "Arial"
    caption.font.size = Pt(8.5)
    caption.font.bold = True
    caption.font.color.rgb = BRAND
    caption.paragraph_format.space_before = Pt(2)
    caption.paragraph_format.space_after = Pt(4)
    caption.paragraph_format.line_spacing = 1.0
    caption.paragraph_format.keep_with_next = True

    for style_name in ("List Bullet",):
        style = styles[style_name]
        style.font.name = "Arial"
        style.font.size = Pt(11)
        style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        style.paragraph_format.space_after = Pt(3)

    for name, size, left_indent, bold in (
        ("TOC 1", 10, 0, True),
        ("TOC 2", 9, 0.55, False),
    ):
        try:
            style = styles[name]
        except KeyError:
            style = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = styles["Normal"]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = bold
        style.font.color.rgb = INK
        style.paragraph_format.line_spacing = 1.0
        style.paragraph_format.space_before = Pt(0)
        style.paragraph_format.space_after = Pt(2)
        style.paragraph_format.left_indent = Cm(left_indent)
        style.paragraph_format.tab_stops.add_tab_stop(
            Cm(CONTENT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
        )


def configure_section(section) -> None:
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)
    section.different_first_page_header_footer = False


def configure_header_footer(section) -> None:
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False

    header = section.header.paragraphs[0]
    header.paragraph_format.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
    add_inline(header, "UAO Neumonía · Informe final del proyecto", size=7.5, color=MUTED)
    header.add_run("\t")
    add_inline(header, "UAO · 2026", size=7.5, color=MUTED)
    add_paragraph_border(header, "bottom", LINE_HEX, 4, 2)

    footer = section.footer.paragraphs[0]
    footer.paragraph_format.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
    add_inline(footer, "Informe final · 16 de diciembre de 2026", size=7.5, color=MUTED)
    footer.add_run("\t")
    add_inline(footer, "Página ", size=7.5, color=MUTED)
    add_field(footer, " PAGE ", "1")
    add_inline(footer, " de ", size=7.5, color=MUTED)
    add_field(footer, " NUMPAGES ", "1")
    for run in footer.runs:
        set_run_font(run, "Arial", 7.5)
        if run.font.color.rgb is None:
            run.font.color.rgb = MUTED


def add_cover(document: DocumentType) -> None:
    """Inserta la portada UAO a página completa y abre la sección de cuerpo."""
    if not COVER.is_file():
        raise FileNotFoundError(f"Falta la portada del informe: {COVER}")
    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(0)
    section.right_margin = Cm(0)
    section.top_margin = Cm(0)
    section.bottom_margin = Cm(0)
    section.header_distance = Cm(0)
    section.footer_distance = Cm(0)
    section.different_first_page_header_footer = False
    for story in (section.header, section.footer):
        for header_paragraph in story.paragraphs:
            header_paragraph.text = ""

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run()
    run.add_picture(str(COVER), width=Cm(21), height=Cm(29.6))


def add_toc_page(document: DocumentType) -> None:
    title = document.add_paragraph()
    title.paragraph_format.space_before = Pt(0)
    title.paragraph_format.space_after = Pt(10)
    add_inline(title, "Contenido", bold=True, size=18, color=BRAND)
    toc = document.add_paragraph()
    toc.paragraph_format.line_spacing = 1.15
    add_toc(toc)
    document.add_page_break()


def column_widths(header: list[str], cols: int) -> list[float]:
    if cols == 2:
        return [5.0, 11.0]
    if cols == 3:
        return [3.8, 6.2, 6.0]
    if cols == 4:
        return [3.0, 4.2, 4.0, 4.8]
    if cols == 5:
        return [2.7, 3.4, 3.4, 3.3, 3.2]
    if cols == 6:
        return [2.2, 2.9, 2.8, 2.8, 2.7, 2.6]
    if cols == 7:
        return [1.8, 2.5, 2.4, 2.3, 2.4, 2.3, 2.3]
    return [CONTENT_WIDTH_CM / cols] * cols


def add_table(document: DocumentType, rows: list[list[str]]) -> None:
    if not rows:
        return
    header, body = rows[0], rows[1:]
    cols = len(header)
    size = 8.0 if cols <= 5 else 7.4
    table = document.add_table(rows=len(body) + 1, cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    set_table_width(table)
    widths = column_widths(header, cols)
    for index, width in enumerate(widths):
        table.columns[index].width = Cm(width)
    for row_index in range(len(body) + 1):
        set_row_cant_split(table.rows[row_index])
    set_repeat_header(table.rows[0])

    for col_index, text in enumerate(header):
        cell = table.cell(0, col_index)
        cell.width = Cm(widths[col_index])
        set_cell_shading(cell, BRAND_HEX)
        set_cell_margins(cell)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_after = Pt(0)
        add_inline(paragraph, text, bold=True, size=size, color=WHITE)

    for row_index, row in enumerate(body, start=1):
        for col_index in range(cols):
            cell = table.cell(row_index, col_index)
            cell.width = Cm(widths[col_index])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            set_cell_margins(cell)
            if row_index % 2 == 0:
                set_cell_shading(cell, SOFT_HEX)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.paragraph_format.space_after = Pt(0)
            text = row[col_index] if col_index < len(row) else ""
            add_inline(paragraph, text, size=size)

    document.add_paragraph().paragraph_format.space_after = Pt(4)


def add_code_block(document: DocumentType, code_lines: list[str]) -> None:
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, LINE_HEX, 4)
    set_table_width(table)
    table.columns[0].width = Cm(CONTENT_WIDTH_CM)
    cell = table.cell(0, 0)
    cell.width = Cm(CONTENT_WIDTH_CM)
    set_cell_shading(cell, SOFT_HEX)
    set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
    first = True
    for line in code_lines:
        paragraph = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(line if line else " ")
        set_run_font(run, "Consolas", 8.5)
        run.font.color.rgb = INK
    document.add_paragraph().paragraph_format.space_after = Pt(2)


def add_image(document: DocumentType, path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"No existe la imagen referenciada en el informe: {path}")
    with PILImage.open(path) as image:
        width_px, height_px = image.size
    aspect = height_px / width_px
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    if CONTENT_WIDTH_CM * aspect <= MAX_IMAGE_HEIGHT_CM:
        run.add_picture(str(path), width=Cm(CONTENT_WIDTH_CM))
    else:
        run.add_picture(str(path), height=Cm(MAX_IMAGE_HEIGHT_CM))


def _flush_paragraph(document: DocumentType, lines: list[str]) -> None:
    if not lines:
        return
    joined = " ".join(line.strip() for line in lines).strip()
    lines.clear()
    if not joined:
        return
    if joined.startswith("**Tabla") or joined.startswith("**Figura"):
        paragraph = document.add_paragraph(style="UAO Informe Caption")
        add_inline(paragraph, joined, size=8.5, color=BRAND)
        return
    paragraph = document.add_paragraph()
    add_inline(paragraph, joined)


def _flush_table(document: DocumentType, rows: list[list[str]]) -> None:
    if not rows:
        return
    body = rows
    if len(rows) >= 2 and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in rows[1]):
        body = [rows[0], *rows[2:]]
    add_table(document, body)
    rows.clear()


def parse_document(document: DocumentType, text: str) -> None:
    lines = text.splitlines()
    paragraph: list[str] = []
    table_rows: list[list[str]] = []
    in_code = False
    code_lines: list[str] = []
    active_item = None
    active_quote = None

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            active_item = None
            active_quote = None
            if in_code:
                _flush_paragraph(document, paragraph)
                _flush_table(document, table_rows)
                add_code_block(document, code_lines)
                code_lines.clear()
                in_code = False
            else:
                _flush_paragraph(document, paragraph)
                _flush_table(document, table_rows)
                in_code = True
            continue
        if in_code:
            code_lines.append(line.rstrip())
            continue
        if not stripped or stripped == "---":
            active_item = None
            active_quote = None
            _flush_paragraph(document, paragraph)
            _flush_table(document, table_rows)
            continue
        if stripped.startswith("|"):
            active_item = None
            active_quote = None
            _flush_paragraph(document, paragraph)
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            table_rows.append(cells)
            continue
        _flush_table(document, table_rows)
        if active_item is not None and line[:1].isspace() and not stripped.startswith("- "):
            add_inline(active_item, " " + stripped)
            continue
        if active_quote is not None and stripped.startswith("> "):
            add_inline(active_quote, " " + stripped[2:], italic=True, color=MUTED)
            continue
        active_quote = None
        caption_match = re.match(r"^\*\*(Tabla|Figura)\s+\d+\.", stripped)
        if caption_match:
            active_item = None
            _flush_paragraph(document, paragraph)
            caption = document.add_paragraph(style="UAO Informe Caption")
            add_inline(caption, stripped, size=8.5, color=BRAND)
        elif stripped.startswith("### "):
            active_item = None
            _flush_paragraph(document, paragraph)
            document.add_heading(stripped[4:], level=3)
        elif stripped.startswith("## "):
            active_item = None
            _flush_paragraph(document, paragraph)
            document.add_heading(stripped[3:], level=2)
        elif stripped.startswith("# "):
            active_item = None
            _flush_paragraph(document, paragraph)
            heading = document.add_heading(stripped[2:], level=1)
            add_paragraph_border(heading, "bottom", BRAND_HEX, 8, 4)
        elif stripped.startswith("- ") or stripped.startswith("* "):
            _flush_paragraph(document, paragraph)
            item = document.add_paragraph(style="List Bullet")
            add_inline(item, stripped[2:])
            active_item = item
        elif re.match(r"^\d+\.\s", stripped):
            _flush_paragraph(document, paragraph)
            item = document.add_paragraph()
            item.paragraph_format.left_indent = Cm(0.8)
            item.paragraph_format.first_line_indent = Cm(-0.8)
            item.paragraph_format.tab_stops.add_tab_stop(Cm(0.8))
            add_inline(item, re.sub(r"^(\d+)\.\s", r"\1.\t", stripped))
            active_item = item
        elif stripped.startswith("> "):
            active_item = None
            _flush_paragraph(document, paragraph)
            quote = document.add_paragraph()
            quote.paragraph_format.left_indent = Cm(0.5)
            add_paragraph_border(quote, "left", BRAND_HEX, 18, 8)
            add_inline(quote, stripped[2:], italic=True, color=MUTED)
            active_quote = quote
        else:
            active_item = None
            image_match = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
            if image_match:
                _flush_paragraph(document, paragraph)
                _flush_table(document, table_rows)
                add_image(document, SOURCE.parent / image_match.group(2))
            else:
                paragraph.append(stripped)

    _flush_paragraph(document, paragraph)
    _flush_table(document, table_rows)
    if code_lines:
        add_code_block(document, code_lines)


def build() -> None:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Falta el Markdown fuente del informe: {SOURCE}")
    document = Document()
    configure_styles(document)
    document.core_properties.title = "UAO Neumonía · Informe final del proyecto"
    document.core_properties.author = (
        "Daniela Olave Alarcón; Jorge Enrique Gutiérrez Ramírez; Javier Henao Hernández"
    )
    document.core_properties.subject = (
        "Informe final: producto, arquitectura, Django, Grad-CAM, pruebas y operación"
    )
    document.core_properties.comments = (
        "Documento académico; herramienta educativa que no constituye diagnóstico médico."
    )
    document.core_properties.keywords = (
        "UAO, Django, PostgreSQL, Grad-CAM, TensorFlow, Railway, pytest, accesibilidad"
    )

    add_cover(document)
    body = document.add_section(WD_SECTION.NEW_PAGE)
    configure_section(body)
    configure_header_footer(body)
    add_toc_page(document)
    parse_document(document, SOURCE.read_text(encoding="utf-8"))

    set_update_fields(document)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUT)
    print(f"Informe DOCX generado: {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    build()
