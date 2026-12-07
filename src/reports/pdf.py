from __future__ import annotations

import io
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.ml.preprocess_img import display_image
from src.ml.read_img import read_image
from src.studies.models import Study

INK = colors.HexColor("#12211F")
MUTED = colors.HexColor("#4E625F")
BRAND = colors.HexColor("#0B4F4A")
ACCENT = colors.HexColor("#B4451F")
LINE = colors.HexColor("#D6DEDB")
SOFT = colors.HexColor("#F2F5F2")


def report_filename(study: Study) -> str:
    """El PDF se titula con la cédula del paciente, como exige el curso."""
    return f"{study.patient.cedula}.pdf"


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            textColor=INK,
            alignment=TA_LEFT,
            spaceAfter=2,
        ),
        "subtitle": ParagraphStyle(
            "ReportSubtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13,
            textColor=MUTED,
        ),
        "h2": ParagraphStyle(
            "ReportH2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=14,
            textColor=BRAND,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "ReportBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=13,
            textColor=INK,
        ),
        "small": ParagraphStyle(
            "ReportSmall",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=MUTED,
        ),
        "label": ParagraphStyle(
            "ReportLabel",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=MUTED,
        ),
        "value": ParagraphStyle(
            "ReportValue",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=12,
            textColor=INK,
        ),
    }


def _png_from_array(array: np.ndarray, size: int = 512) -> io.BytesIO:
    image = PILImage.fromarray(display_image(array, size=size))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    buffer.seek(0)
    return buffer


def _png_from_path(path: str, size: int = 512) -> io.BytesIO:
    with PILImage.open(path) as image:
        rgb = image.convert("RGB")
        rgb.thumbnail((size, size))
        buffer = io.BytesIO()
        rgb.save(buffer, format="PNG", optimize=True)
    buffer.seek(0)
    return buffer


def _study_images(study: Study) -> tuple[io.BytesIO, io.BytesIO | None]:
    loaded = read_image(study.original_image.path)
    original = _png_from_array(loaded.array)
    heatmap = None
    if study.heatmap_image:
        heatmap = _png_from_path(study.heatmap_image.path)
    return original, heatmap


def _footer(canvas, doc) -> None:
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.6)
    canvas.line(18 * mm, 16 * mm, width - 18 * mm, 16 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        18 * mm,
        11 * mm,
        "Documento educativo. No constituye diagnóstico médico definitivo.",
    )
    canvas.drawRightString(width - 18 * mm, 11 * mm, f"Página {doc.page}")
    canvas.restoreState()


def _data_table(rows: list[tuple[str, str]], styles: dict) -> Table:
    data = [
        [Paragraph(escape(label), styles["label"]), Paragraph(escape(value), styles["value"])]
        for label, value in rows
    ]
    table = Table(data, colWidths=[42 * mm, 120 * mm], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
            ]
        )
    )
    return table


def build_report_pdf(study: Study) -> bytes:
    """Construye el informe clínico en PDF y devuelve los bytes."""
    styles = _styles()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=22 * mm,
        title=study.report_title,
        author="UAO Neumonía",
        subject="Informe clínico educativo",
    )

    original, heatmap = _study_images(study)
    story: list = []

    story.append(Paragraph("Informe clínico", styles["title"]))
    story.append(Paragraph(f"Cédula {escape(study.patient.cedula)}", styles["subtitle"]))
    story.append(Spacer(1, 4 * mm))
    story.append(
        Paragraph(
            "Herramienta educativa de apoyo a la lectura de radiografías de tórax. "
            "Los resultados del modelo no reemplazan el criterio de un profesional de la salud.",
            styles["small"],
        )
    )
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph("Paciente y estudio", styles["h2"]))
    story.append(
        _data_table(
            [
                ("Nombre", study.patient.full_name),
                ("Cédula", study.patient.cedula),
                ("Edad", study.patient.age_display),
                ("Sexo", study.patient.get_sex_display() or "No registrado"),
                ("Fecha del estudio", study.study_date.strftime("%d/%m/%Y")),
                ("Identificador interno", str(study.pk)),
            ],
            styles,
        )
    )
    story.append(Spacer(1, 2 * mm))

    story.append(Paragraph("Resultado del apoyo diagnóstico", styles["h2"]))
    probability = study.probability_percent if study.probability is not None else "No disponible"
    mode_label = (
        "Demostración (sin modelo clínico validado)"
        if study.predictor_mode == "demo"
        else "Modelo entrenado"
    )
    story.append(
        _data_table(
            [
                ("Clase sugerida", study.get_prediction_display() or "Sin resultado"),
                ("Probabilidad", probability),
                ("Versión del modelo", study.model_version or "No registrada"),
                ("Modo de inferencia", mode_label),
            ],
            styles,
        )
    )
    if study.predictor_mode == "demo":
        story.append(Spacer(1, 2 * mm))
        story.append(
            Paragraph(
                "Aviso: este estudio se procesó en modo demostración. La clase y la "
                "probabilidad provienen de una heurística docente y no de un modelo "
                "entrenado con datos clínicos validados.",
                styles["small"],
            )
        )

    story.append(Paragraph("Imágenes", styles["h2"]))
    image_cells = [Paragraph("Radiografía original", styles["label"])]
    captions = ["Radiografía original"]
    if heatmap is not None:
        image_cells = []
        captions.append(
            "Grad-CAM" if study.predictor_mode != "demo" else "Mapa de referencia (demo)"
        )
        for caption in captions:
            image_cells.append(Paragraph(escape(caption), styles["label"]))
        images = [
            Image(original, width=78 * mm, height=78 * mm),
            Image(heatmap, width=78 * mm, height=78 * mm),
        ]
        grid = Table(
            [[images[0], images[1]], [image_cells[0], image_cells[1]]],
            colWidths=[81 * mm, 81 * mm],
            hAlign="LEFT",
        )
    else:
        images = [Image(original, width=90 * mm, height=90 * mm)]
        grid = Table(
            [[images[0]], [Paragraph("Radiografía original", styles["label"])]],
            colWidths=[90 * mm],
            hAlign="LEFT",
        )
    grid.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
                ("TOPPADDING", (0, 1), (-1, 1), 1.5 * mm),
            ]
        )
    )
    story.append(grid)
    story.append(Spacer(1, 3 * mm))

    story.append(
        KeepTogether(
            [
                Paragraph("Impresión diagnóstica del profesional", styles["h2"]),
                Paragraph(
                    escape(study.professional_impression or "Pendiente de revisión."),
                    styles["body"],
                ),
            ]
        )
    )
    story.append(Spacer(1, 2 * mm))
    story.append(
        KeepTogether(
            [
                Paragraph("Recomendaciones", styles["h2"]),
                Paragraph(
                    escape(study.recommendations or "Sin recomendaciones registradas."),
                    styles["body"],
                ),
            ]
        )
    )

    story.append(Spacer(1, 4 * mm))
    disclaimer = Table(
        [
            [
                Paragraph(
                    "Este informe se genera con fines educativos en el marco del curso "
                    "Desarrollo de Proyectos de Inteligencia Artificial (UAO). No es un "
                    "diagnóstico médico. Un profesional de la salud debe interpretar la "
                    "radiografía y confirmar cualquier hallazgo. Si presentas síntomas "
                    "respiratorios, acude a atención médica.",
                    styles["small"],
                )
            ]
        ],
        colWidths=[174 * mm],
    )
    disclaimer.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SOFT),
                ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(disclaimer)

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
