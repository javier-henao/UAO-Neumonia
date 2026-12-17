"""Genera la portada institucional UAO del informe final de UAO Neumonía.

Reutiliza la convención visual del banner oficial UAO (logo, color crema y
fotografías del campus) y compone una portada A4 con los datos del proyecto.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BANNER = ROOT / "docs" / "figures" / "informe" / "uao_banner.jpg"
OUT = ROOT / "docs" / "figures" / "informe" / "cover_informe.jpg"

CREAM = "#FBF5EC"
RED = "#FF051E"
MAROON = "#8A1428"
BURGUNDY = "#AC0B32"
INK = "#2B2320"
MUTED = "#6E5A55"

BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
REGULAR = "/System/Library/Fonts/Supplemental/Arial.ttf"
ITALIC = "/System/Library/Fonts/Supplemental/Arial Italic.ttf"

WIDTH, HEIGHT = 2480, 3508  # A4 a 300 dpi
FINAL_WIDTH, FINAL_HEIGHT = 1654, 2339  # ~200 dpi para mantener el DOCX liviano


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=fnt)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_lines(
    draw: ImageDraw.ImageDraw, lines: list[str], x: int, y: int, fnt, fill: str, line_height: int
) -> int:
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += line_height
    return y


def build() -> None:
    if not BANNER.is_file():
        raise FileNotFoundError(f"Falta el banner UAO: {BANNER}")

    image = Image.new("RGB", (WIDTH, HEIGHT), CREAM)
    draw = ImageDraw.Draw(image)

    banner = Image.open(BANNER).convert("RGB")
    banner_height = round(banner.height * WIDTH / banner.width)
    banner = banner.resize((WIDTH, banner_height), Image.Resampling.LANCZOS)
    image.paste(banner, (0, 0))

    draw.rectangle((180, 1450, 2300, 1455), fill=MAROON)

    label = font(BOLD, 32)
    draw.text((250, 1512), "INFORME FINAL · PROYECTO DE IA-ML", font=label, fill=RED)

    title = font(BOLD, 102)
    title_lines = wrap(
        draw,
        "UAO Neumonía: una segunda lectura trazable para cada radiografía",
        title,
        2080,
    )
    y = draw_lines(draw, title_lines, 250, 1575, title, RED, 116)

    subtitle = font(BOLD, 46)
    subtitle_lines = wrap(
        draw,
        "Informe final: producto, arquitectura, Django, Grad-CAM, pruebas y operación",
        subtitle,
        2080,
    )
    y = draw_lines(draw, subtitle_lines, 250, y + 26, subtitle, MAROON, 56)
    y += 30

    program = font(REGULAR, 38)
    draw.text(
        (250, y),
        "Desarrollo de Proyectos de Inteligencia Artificial · 2026-6B",
        font=program,
        fill=INK,
    )

    draw.rectangle((250, y + 64, 2230, y + 68), fill="#E4CFC5")

    info_top = y + 112
    section = font(BOLD, 28)
    value = font(REGULAR, 38)
    rows = [
        (
            "EQUIPO",
            "Daniela Olave Alarcón · Jorge Enrique Gutiérrez Ramírez · Javier Henao Hernández",
        ),
        ("DOCENTE", "Jan Polanco Velasco"),
        ("FACULTAD", "Facultad de Ingeniería · Universidad Autónoma de Occidente"),
        ("FECHA", "Cali, Colombia · 16 de diciembre de 2026"),
        ("VERSIÓN", "1.0"),
    ]
    for index, (heading, detail) in enumerate(rows):
        row_y = info_top + index * 106
        draw.text((250, row_y), heading, font=section, fill=BURGUNDY)
        draw.text((250, row_y + 36), detail, font=value, fill=INK)

    description = font(ITALIC, 34)
    draw.text(
        (250, info_top + 5 * 106 + 16),
        "Entrega final: código, pruebas unitarias, servicios, despliegue y evidencias.",
        font=description,
        fill=MAROON,
    )

    abstract_top = info_top + 5 * 106 + 94
    draw.rectangle((250, abstract_top, 2230, abstract_top + 3), fill="#E4CFC5")
    abstract = font(REGULAR, 32)
    abstract_lines = wrap(
        draw,
        "Plataforma web académica mobile-first que convierte un detector de neumonía de escritorio "
        "en un expediente multiusuario con panel profesional, portal del paciente, informes PDF "
        "versionados, Grad-CAM y trazabilidad auditable. Django, PostgreSQL, Railway y 294 casos de prueba.",
        abstract,
        1980,
    )
    draw_lines(draw, abstract_lines, 250, abstract_top + 28, abstract, MUTED, 46)

    draw.rectangle((0, HEIGHT - 78, WIDTH, HEIGHT), fill=MAROON)
    note = font(REGULAR, 30)
    note_lines = wrap(
        draw,
        "Documento académico. No es un dispositivo médico ni reemplaza la lectura de un profesional; "
        "no se usaron datos de pacientes reales.",
        note,
        2060,
    )
    draw_lines(draw, note_lines, 250, HEIGHT - 210, note, MUTED, 42)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    final = image.resize((FINAL_WIDTH, FINAL_HEIGHT), Image.Resampling.LANCZOS)
    final.save(OUT, "JPEG", quality=82, optimize=True, progressive=True)
    print(f"Portada UAO del informe generada: {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    build()
