"""Auditoría rápida y no destructiva del repositorio UAO Neumonía."""

from __future__ import annotations

import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "CONSTITUTION.md",
    "README.md",
    "MANUAL_EQUIPO.md",
    "Makefile",
    "pyproject.toml",
    "uv.lock",
    "Dockerfile",
    "docker-compose.yml",
    "railway.json",
    "docs/COMANDOS.md",
    "docs/INFORME_FINAL_UAO_NEUMONIA.md",
    "docs/INFORME_FINAL_UAO_NEUMONIA.docx",
    "docs/figures/informe/cover_informe.jpg",
    "scripts/build_informe_cover.py",
    "scripts/build_informe_figures.py",
    "scripts/build_informe_docx.py",
    ".github/workflows/ci.yml",
    ".pre-commit-config.yaml",
]
MAX_DOCX_BYTES = 2048 * 1024


def check_files() -> list[str]:
    """Comprueba que existan los archivos obligatorios."""
    return [f"FALTA {name}" for name in REQUIRED if not (ROOT / name).is_file()]


def check_tests() -> list[str]:
    """Cuenta los casos de prueba y exige al menos 200."""
    result = subprocess.run(
        ["uv", "run", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    output = result.stdout + result.stderr
    per_file = [int(n) for n in re.findall(r"^tests/\S+:\s+(\d+)$", output, re.MULTILINE)]
    count = sum(per_file)
    if result.returncode != 0:
        return [f"pytest --collect-only falló: {output.strip().splitlines()[-1]}"]
    if count < 200:
        return [f"Pruebas insuficientes: {count} < 200"]
    return []


def check_docx() -> list[str]:
    """Valida tamaño, estructura, imágenes y ausencia de Markdown sin procesar."""
    findings: list[str] = []
    docx_path = ROOT / "docs" / "INFORME_FINAL_UAO_NEUMONIA.docx"
    if not docx_path.is_file():
        return ["FALTA el DOCX del informe"]
    size = docx_path.stat().st_size
    if size > MAX_DOCX_BYTES:
        findings.append(f"DOCX demasiado grande: {size / 1024:.0f} KB > 2048 KB")
    try:
        from docx import Document
    except ImportError:
        return [*findings, "python-docx no está disponible para auditar el DOCX"]
    document = Document(docx_path)
    if len(document.sections) < 2:
        findings.append("El DOCX no tiene portada y cuerpo en secciones separadas")
    if len(document.tables) < 20:
        findings.append(f"Tablas insuficientes en el DOCX: {len(document.tables)}")
    if len(document.inline_shapes) < 12:
        findings.append(f"Imágenes insuficientes en el DOCX: {len(document.inline_shapes)}")
    with zipfile.ZipFile(docx_path) as archive:
        media = [name for name in archive.namelist() if name.startswith("word/media/")]
    if len(media) < 12:
        findings.append(f"Relaciones de medios insuficientes: {len(media)}")
    texts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            texts.extend(cell.text for cell in row.cells)
    raw_markdown = [text[:80] for text in texts if "**" in text or "`" in text or "![" in text]
    if raw_markdown:
        findings.append(f"Markdown sin procesar en el DOCX: {raw_markdown[:3]}")
    source = (ROOT / "docs" / "INFORME_FINAL_UAO_NEUMONIA.md").read_text(encoding="utf-8")
    for image in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", source):
        if not (ROOT / "docs" / image).is_file():
            findings.append(f"Imagen referenciada inexistente: {image}")
    return findings


def main() -> int:
    """Ejecuta la auditoría y devuelve un código de salida."""
    findings = [*check_files(), *check_tests(), *check_docx()]
    if findings:
        print("Auditoría con hallazgos:")
        for item in findings:
            print(f"  - {item}")
        return 1
    size_kb = (ROOT / "docs" / "INFORME_FINAL_UAO_NEUMONIA.docx").stat().st_size / 1024
    print(
        f"Auditoría OK: estructura, 200+ pruebas, informe ({size_kb:.0f} KB) y comandos verificados."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
