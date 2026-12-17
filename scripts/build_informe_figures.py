"""Genera los diagramas propios del informe final de UAO Neumonía.

Dibuja con Pillow cuatro figuras explicativas usando la paleta institucional UAO:
arquitectura general, flujo de carga e inferencia, CI/CD y modelo de datos.
Las imágenes se guardan en ``docs/figures/informe/`` en JPEG optimizado.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "figures" / "informe"

CREAM = "#FBF5EC"
WHITE = "#FFFFFF"
MAROON = "#8A1428"
BURGUNDY = "#AC0B32"
RED = "#FF051E"
INK = "#2B2320"
MUTED = "#6E5A55"
LINE = "#E4CFC5"
SOFT = "#F3E4D8"
TEAL = "#0B4F4A"
TEAL_SOFT = "#E3F0EC"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_REGULAR = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_ITALIC = "/System/Library/Fonts/Supplemental/Arial Italic.ttf"


def font(size: int, *, bold: bool = False, italic: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_ITALIC if italic else FONT_REGULAR
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        words = paragraph.split()
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if draw.textbbox((0, 0), candidate, font=fnt)[2] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current or not words:
            lines.append(current)
    return lines


def text_block(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    fnt,
    fill: str,
    max_width: int,
    line_height: int,
) -> int:
    x, y = xy
    for line in wrap(draw, text, fnt, max_width):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += line_height
    return y


def rounded(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: str = WHITE,
    outline: str = LINE,
    width: int = 3,
    radius: int = 18,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    color: str = MAROON,
    width: int = 5,
    head: int = 16,
) -> None:
    import math

    draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    left = (
        end[0] - head * math.cos(angle - math.pi / 7),
        end[1] - head * math.sin(angle - math.pi / 7),
    )
    right = (
        end[0] - head * math.cos(angle + math.pi / 7),
        end[1] - head * math.sin(angle + math.pi / 7),
    )
    draw.polygon([end, left, right], fill=color)


def badge(draw: ImageDraw.ImageDraw, xy: tuple[int, int], label: str, fill: str = MAROON) -> None:
    fnt = font(24, bold=True)
    x, y = xy
    width = draw.textbbox((0, 0), label, font=fnt)[2] + 34
    rounded(draw, (x, y, x + width, y + 46), fill=fill, outline=fill, width=1, radius=23)
    draw.text((x + 17, y + 10), label, font=fnt, fill=WHITE)


def save(image: Image.Image, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / name
    if image.width > 1400:
        height = round(image.height * 1400 / image.width)
        image = image.resize((1400, height), Image.Resampling.LANCZOS)
    image.save(path, "JPEG", quality=74, optimize=True, progressive=True)
    print(f"Figura generada: {path.relative_to(ROOT)} ({path.stat().st_size / 1024:.0f} KB)")


def new_canvas(
    width: int, height: int, title: str, subtitle: str
) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (width, height), CREAM)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, 22), fill=MAROON)
    draw.text((70, 58), title, font=font(46, bold=True), fill=MAROON)
    draw.text((70, 120), subtitle, font=font(25), fill=MUTED)
    return image, draw


def build_arquitectura() -> None:
    width, height = 1800, 1120
    image, draw = new_canvas(
        width,
        height,
        "Arquitectura general de UAO Neumonía",
        "Django server-side + pipeline de imágenes + PostgreSQL + almacenamiento privado",
    )

    # Usuarios
    rounded(draw, (70, 210, 330, 370), fill=WHITE)
    draw.text((95, 228), "Usuarios", font=font(24, bold=True), fill=BURGUNDY)
    text_block(
        draw,
        (95, 268),
        "Profesional de salud (panel) y paciente (portal)",
        font(24),
        INK,
        210,
        31,
    )
    rounded(draw, (70, 430, 330, 570), fill=SOFT, outline=LINE)
    text_block(
        draw,
        (95, 450),
        "HTTPS · sesiones · roles doctor / patient / admin",
        font(23),
        INK,
        210,
        31,
    )

    # Núcleo Django
    rounded(draw, (430, 200, 1250, 720), fill=WHITE, outline=MAROON, width=4)
    draw.text(
        (470, 226), "Django 6.1 · Gunicorn · WhiteNoise", font=font(31, bold=True), fill=MAROON
    )
    draw.text(
        (470, 270),
        "Aplicación server-side (plantillas + vistas autenticadas)",
        font=font(22),
        fill=MUTED,
    )

    apps = [
        ("core", "portada, panel,\n/salud/,\nmiddleware"),
        ("accounts", "usuario, rol,\nlogin por correo"),
        ("patients", "paciente,\nconsentimientos,\nportal"),
        ("studies", "estudio, carga,\ninferencia,\nbitácora"),
        ("reports", "PDF versionado,\ncorreo,\nentregas"),
    ]
    x = 462
    for name, detail in apps:
        rounded(draw, (x, 320, x + 144, 470), fill=SOFT, outline=LINE, width=2, radius=12)
        draw.text((x + 12, 334), name, font=font(23, bold=True), fill=BURGUNDY)
        yy = 372
        for line in detail.split("\n"):
            draw.text((x + 12, yy), line, font=font(16), fill=INK)
            yy += 22
        x += 148

    rounded(draw, (470, 500, 1210, 670), fill=TEAL_SOFT, outline=TEAL, width=3, radius=12)
    draw.text((492, 516), "src/ml · pipeline de imágenes", font=font(25, bold=True), fill=TEAL)
    text_block(
        draw,
        (492, 558),
        "read_img → preprocess_img → load_model / integrator → grad_cam → ui",
        font(24),
        INK,
        690,
        32,
    )
    draw.text(
        (492, 616),
        "Seis módulos con responsabilidad única, sin acceso a base de datos",
        font=font(21, italic=True),
        fill=MUTED,
    )

    # Servicios derecha
    services = [
        (
            1330,
            200,
            "PostgreSQL 17",
            "usuarios, pacientes, estudios,\ninformes, eventos y entregas",
            MAROON,
        ),
        (
            1330,
            345,
            "Almacenamiento privado",
            "original, mapa de calor y PDF\nvía vistas autenticadas",
            MAROON,
        ),
        (
            1330,
            490,
            "TensorFlow + conv_MLP_84.h5",
            "extra opcional ml; Grad-CAM\nen capa conv10_thisone",
            TEAL,
        ),
        (
            1330,
            635,
            "Correo (SMTP o consola)",
            "envío autorizado con adjunto\n<cedula>.pdf y registro",
            MAROON,
        ),
    ]
    for x0, y0, title, detail, color in services:
        rounded(draw, (x0, y0, 1730, y0 + 125), fill=WHITE, outline=color, width=3, radius=14)
        draw.text((x0 + 22, y0 + 16), title, font=font(24, bold=True), fill=color)
        yy = y0 + 52
        for line in detail.split("\n"):
            draw.text((x0 + 22, yy), line, font=font(20), fill=INK)
            yy += 26

    arrow(draw, (330, 290), (430, 330), MAROON)
    arrow(draw, (330, 485), (430, 520), MAROON)
    arrow(draw, (1250, 270), (1330, 262), MAROON)
    arrow(draw, (1250, 360), (1330, 407), MAROON)
    arrow(draw, (1210, 585), (1330, 552), TEAL)
    arrow(draw, (1250, 450), (1330, 697), MAROON)

    rounded(draw, (70, 780, 1730, 920), fill=WHITE, outline=LINE, width=2, radius=14)
    draw.text((95, 800), "Operación", font=font(25, bold=True), fill=BURGUNDY)
    text_block(
        draw,
        (95, 840),
        "Dockerfile (python:3.13-slim) · Railway construye desde main · scripts/start.sh ejecuta migrate, "
        "collectstatic y Gunicorn · healthcheck /salud/ · volumen /app/data para modelo y media",
        font(23),
        INK,
        1580,
        32,
    )
    draw.text(
        (70, 960),
        "Fuente: README.md, docs/arquitectura.md, src/config/settings.py, src/config/urls.py y Dockerfile.",
        font=font(20, italic=True),
        fill=MUTED,
    )
    save(image, "diagrama_arquitectura.jpg")


def build_flujo() -> None:
    width, height = 1800, 1100
    image, draw = new_canvas(
        width,
        height,
        "Flujo de carga, inferencia y publicación de un estudio",
        "Las decisiones de validación y los estados del estudio se registran en la bitácora",
    )

    steps = [
        (
            "1 · Subida validada",
            "Extensión .dcm/.dicom/.jpg/.jpeg/.png; tamaño > 0 y ≤ 15 MB. Errores: InvalidUpload / ValidationError.",
            MAROON,
        ),
        (
            "2 · Estudio en borrador",
            "Study(draft) guarda la imagen privada con UUID y calcula SHA-256. Evento created.",
            MAROON,
        ),
        (
            "3 · Lectura de imagen",
            "read_img: DICOM con pydicom (MONOCHROME1/2, multifotograma, rescale) o JPEG/PNG con OpenCV → RGB uint8.",
            TEAL,
        ),
        (
            "4 · Preprocesamiento",
            "Validar vacío/no numérico/NaN/inf → resize 512x512 → gris → CLAHE (2.0; 4x4) → float32 [0,1] → (1,512,512,1).",
            TEAL,
        ),
        (
            "5 · Predicción",
            "ML_DEMO_MODE=True → DemoPredictor (heurística). False → TensorFlowPredictor con conv_MLP_84.h5; clases bacterial/normal/viral.",
            TEAL,
        ),
        (
            "6 · Explicabilidad",
            "Grad-CAM real sobre conv10_thisone. Si falla, mapa de referencia de saliencia y warning explícito.",
            TEAL,
        ),
        (
            "7 · Estudio procesado",
            "Overlay PNG guardado; Study(processed) con clase, probabilidad, versión, modo y tiempo. Evento processed.",
            MAROON,
        ),
        (
            "8 · Revisión y publicación",
            "El profesional exige impresión (≥ 20 caracteres) y recomendaciones (≥ 15). Estado published + evento.",
            MAROON,
        ),
    ]
    positions = [
        (70, 190),
        (475, 190),
        (880, 190),
        (1285, 190),
        (1285, 530),
        (880, 530),
        (475, 530),
        (70, 530),
    ]
    box_w, box_h = 380, 280
    for (title, detail, color), (x, y) in zip(steps, positions, strict=True):
        rounded(draw, (x, y, x + box_w, y + box_h), fill=WHITE, outline=color, width=3, radius=16)
        draw.text((x + 20, y + 18), title, font=font(24, bold=True), fill=color)
        text_block(draw, (x + 20, y + 62), detail, font(21), INK, box_w - 40, 28)

    for idx in range(3):
        x1 = positions[idx][0] + box_w
        x2 = positions[idx + 1][0]
        arrow(draw, (x1 + 4, 330), (x2 - 4, 330), MAROON)
    arrow(draw, (1475, 470), (1475, 526), MAROON)
    for idx in range(4, 7):
        x1 = positions[idx][0]
        x2 = positions[idx + 1][0] + box_w
        arrow(draw, (x1 - 4, 670), (x2 + 4, 670), MAROON)

    # Guardrail y salida
    rounded(draw, (70, 850, 810, 1000), fill=SOFT, outline=RED, width=3, radius=14)
    draw.text(
        (92, 866), "Guardrail de validación (spec 001)", font=font(24, bold=True), fill=BURGUNDY
    )
    text_block(
        draw,
        (92, 904),
        "PreprocessError ante arreglo vacío, NaN o infinito. create_study deja el estudio en draft, "
        "registra el motivo en notes y no guarda predicción.",
        font(21),
        INK,
        690,
        27,
    )
    rounded(draw, (880, 850, 1730, 1000), fill=WHITE, outline=MAROON, width=3, radius=14)
    draw.text(
        (902, 866), "Salida: PDF versionado y trazabilidad", font=font(24, bold=True), fill=MAROON
    )
    text_block(
        draw,
        (902, 904),
        "generate_report crea ClinicalReport v1, v2… con SHA-256 propio; la descarga se llama "
        "<cedula>.pdf. Si el paciente autoriza, send_report_email registra EmailDelivery.",
        font(21),
        INK,
        805,
        27,
    )
    draw.text(
        (70, 1038),
        "Fuente: src/studies/services.py, src/ml/*.py, src/reports/services.py y docs/arquitectura.md.",
        font=font(20, italic=True),
        fill=MUTED,
    )
    save(image, "diagrama_flujo_inferencia.jpg")


def build_cicd() -> None:
    width, height = 1800, 980
    image, draw = new_canvas(
        width,
        height,
        "CI/CD y despliegue en Railway",
        "Del pull request al contenedor con healthcheck; el despliegue sale del código versionado",
    )

    rounded(draw, (70, 200, 390, 430), fill=WHITE, outline=MAROON, width=3, radius=14)
    draw.text((92, 220), "Desarrollo", font=font(26, bold=True), fill=MAROON)
    text_block(
        draw,
        (92, 264),
        "Rama feat/, fix/, docs/…\nConventional Commits\nmake check local\npre-commit (higiene, Ruff, uv-lock)",
        font(21),
        INK,
        280,
        29,
    )

    rounded(draw, (470, 180, 1120, 470), fill=WHITE, outline=BURGUNDY, width=3, radius=14)
    draw.text(
        (492, 198), "GitHub Actions · push / pull_request", font=font(25, bold=True), fill=BURGUNDY
    )
    text_block(
        draw,
        (492, 240),
        "Calidad y pruebas (ubuntu-latest + PostgreSQL 17 alpine):\n"
        "uv sync --frozen → ruff check → ruff format --check → ty check src → pytest -q → manage.py check.\n"
        "Manual del equipo: exige MANUAL_EQUIPO.md si el PR toca código o infraestructura.\n"
        "Eliminar rama fusionada: borra la rama head tras squash and merge.",
        font(20),
        INK,
        600,
        28,
    )

    rounded(draw, (1200, 200, 1730, 430), fill=SOFT, outline=LINE, width=2, radius=14)
    draw.text((1222, 218), "Estado verificado al corte", font=font(24, bold=True), fill=BURGUNDY)
    text_block(
        draw,
        (1222, 258),
        "294 casos recolectados · 293 pass + 1 skip sin extra ml · cobertura 89 %.\n"
        "PR #3 y #4-#7 fusionados. CI de main en rojo tras Django 6.1.4 por aviso EMAIL_*; "
        "el PR del informe agrega un filtro específico en pytest y documenta la migración a MAILERS.",
        font(19),
        INK,
        485,
        25,
    )

    rounded(draw, (70, 520, 610, 760), fill=WHITE, outline=MAROON, width=3, radius=14)
    draw.text((92, 538), "Build (Dockerfile)", font=font(25, bold=True), fill=MAROON)
    text_block(
        draw,
        (92, 580),
        "python:3.13-slim + uv 0.13\nuv sync --frozen --no-dev --extra ml\ncollectstatic en build\nEXPOSE 8000 · CMD scripts/start.sh",
        font(21),
        INK,
        490,
        29,
    )

    rounded(draw, (690, 520, 1250, 760), fill=WHITE, outline=MAROON, width=3, radius=14)
    draw.text((712, 538), "Arranque (scripts/start.sh)", font=font(25, bold=True), fill=MAROON)
    text_block(
        draw,
        (712, 580),
        "migrate --noinput\ncollectstatic --noinput\ngunicorn src.config.wsgi:application\n0.0.0.0:$PORT · 3 workers · timeout 120 s",
        font(21),
        INK,
        510,
        29,
    )

    rounded(draw, (1330, 520, 1730, 760), fill=TEAL_SOFT, outline=TEAL, width=3, radius=14)
    draw.text((1352, 538), "Railway", font=font(25, bold=True), fill=TEAL)
    text_block(
        draw,
        (1352, 580),
        "healthcheck /salud/ (120 s)\nrestart ON_FAILURE (5)\nPostgreSQL gestionado\nvolumen /app/data",
        font(21),
        INK,
        350,
        29,
    )

    arrow(draw, (390, 310), (466, 310), MAROON)
    arrow(draw, (1120, 310), (1196, 310), MAROON)
    arrow(draw, (340, 430), (340, 516), MAROON)
    arrow(draw, (610, 640), (686, 640), MAROON)
    arrow(draw, (1250, 640), (1326, 640), MAROON)

    rounded(draw, (70, 810, 1730, 930), fill=WHITE, outline=LINE, width=2, radius=14)
    draw.text(
        (92, 826),
        "Rollback recomendado (procedimiento propuesto, no ensayado en producción)",
        font=font(23, bold=True),
        fill=BURGUNDY,
    )
    text_block(
        draw,
        (92, 862),
        "Opción 1: git revert <commit> en main y push → Railway reconstruye. Opción 2: redeploy de un build anterior desde Railway. "
        "Verificar /salud/ y logs; no hay RUNBOOK.md ni prueba de rollback documentada en el repositorio.",
        font(20),
        INK,
        1600,
        26,
    )
    draw.text(
        (70, 948),
        "Fuente: .github/workflows/*.yml, Dockerfile, railway.json, scripts/start.sh y README.md.",
        font=font(20, italic=True),
        fill=MUTED,
    )
    save(image, "diagrama_cicd.jpg")


def build_modelo_datos() -> None:
    width, height = 1800, 1120
    image, draw = new_canvas(
        width,
        height,
        "Modelo de datos y trazabilidad",
        "Claves, relaciones y estados principales definidos en las migraciones de Django",
    )

    def entity(
        x: int,
        y: int,
        w: int,
        h: int,
        title: str,
        lines: list[str],
        color: str = MAROON,
    ) -> tuple[int, int, int, int]:
        rounded(draw, (x, y, x + w, y + h), fill=WHITE, outline=color, width=3, radius=14)
        draw.rectangle((x, y, x + w, y + 50), fill=color)
        draw.text((x + 18, y + 12), title, font=font(25, bold=True), fill=WHITE)
        yy = y + 64
        for line in lines:
            draw.text((x + 18, yy), line, font=font(19), fill=INK)
            yy += 26
        return (x, y, x + w, y + h)

    entity(
        70,
        190,
        430,
        220,
        "User (accounts)",
        [
            "email único · role: doctor | patient | admin",
            "cedula (5-15 dígitos, pacientes)",
            "profession · license_number",
            "is_doctor / is_patient (propiedades)",
        ],
    )
    entity(
        590,
        190,
        430,
        250,
        "Patient",
        [
            "cedula única (indexada)",
            "first_name, last_name, birth_date, sex",
            "email, phone, notes",
            "consent_data · consent_email",
            "user OneToOne opcional · created_by FK",
        ],
    )
    entity(
        1110,
        190,
        620,
        290,
        "Study",
        [
            "id UUID (PK) · patient FK · created_by FK",
            "status: draft | processed | published | archived",
            "original_image · heatmap_image · image_sha256",
            "prediction: bacterial | viral | normal",
            "probability · model_version · predictor_mode",
            "inference_seconds · professional_impression",
            "recommendations · published_at · published_by",
        ],
    )
    entity(
        70,
        600,
        520,
        260,
        "StudyEvent (bitácora)",
        [
            "study FK · kind (9 tipos)",
            "created | processed | viewed | published",
            "generated | downloaded | reprinted",
            "emailed | access_denied",
            "actor FK nullable · detail JSON",
            "ip_address · user_agent · created_at",
        ],
    )
    entity(
        680,
        600,
        500,
        250,
        "ClinicalReport",
        [
            "study FK · version (única por estudio)",
            "pdf_file → informe-vN.pdf",
            "sha256 · title · created_by FK",
            "created_at · emailed_at",
            "download_filename = <cedula>.pdf",
        ],
    )
    entity(
        1270,
        600,
        460,
        250,
        "EmailDelivery",
        [
            "report FK · recipient · created_by FK",
            "status: pending | sent | simulated | failed",
            "error · created_at · sent_at",
            "mark_sent() · mark_failed()",
        ],
    )

    arrow(draw, (500, 290), (586, 290), MAROON)
    draw.text((506, 258), "0..1", font=font(20, bold=True), fill=MUTED)
    arrow(draw, (1020, 310), (1106, 310), MAROON)
    draw.text((1028, 278), "1..*", font=font(20, bold=True), fill=MUTED)
    arrow(draw, (1210, 480), (360, 596), MAROON)
    draw.text((590, 498), "1..* eventos por estudio", font=font(21, bold=True), fill=MUTED)
    arrow(draw, (1500, 480), (960, 596), MAROON)
    draw.text((1160, 498), "1..* informes versionados", font=font(21, bold=True), fill=MUTED)
    arrow(draw, (1180, 760), (1266, 760), MAROON)
    draw.text((1192, 728), "1..*", font=font(20, bold=True), fill=MUTED)

    rounded(draw, (70, 930, 1730, 1060), fill=SOFT, outline=LINE, width=2, radius=12)
    text_block(
        draw,
        (92, 948),
        "Reglas: el paciente solo ve estudios publicados propios · medios privados sin MEDIA_URL pública · "
        "reimprimir crea v2, v3… sin sobrescribir · los eventos y las entregas registran actor y fecha.",
        font(21),
        INK,
        1600,
        29,
    )
    draw.text(
        (70, 1076),
        "Fuente: src/accounts/models.py, src/patients/models.py, src/studies/models.py y src/reports/models.py.",
        font=font(20, italic=True),
        fill=MUTED,
    )
    save(image, "diagrama_modelo_datos.jpg")


def main() -> None:
    build_arquitectura()
    build_flujo()
    build_cicd()
    build_modelo_datos()


if __name__ == "__main__":
    main()
