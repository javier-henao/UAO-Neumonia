"""Verifica que docs/COMANDOS.md cubra targets, scripts, extras, variables y endpoints."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "COMANDOS.md"
MAKEFILE = ROOT / "Makefile"
PYPROJECT = ROOT / "pyproject.toml"
ENV_EXAMPLE = ROOT / ".env.example"

EXPECTED_ENDPOINTS = [
    "/",
    "/panel/",
    "/como-funciona/",
    "/para-pacientes/",
    "/privacidad/",
    "/salud/",
    "/cuenta/entrar/",
    "/cuenta/salir/",
    "/cuenta/perfil/",
    "/cuenta/clave/",
    "/pacientes/",
    "/pacientes/nuevo/",
    "/pacientes/mi-historial/",
    "/pacientes/mis-datos/",
    "/pacientes/<cedula>/",
    "/pacientes/<cedula>/editar/",
    "/pacientes/<cedula>/acceso/",
    "/estudios/nuevo/",
    "/estudios/<uuid>/",
    "/estudios/<uuid>/publicar/",
    "/estudios/<uuid>/imagen/",
    "/estudios/<uuid>/mapa/",
    "/informes/",
    "/informes/<uuid>/generar/",
    "/informes/<uuid>/<version>/",
    "/informes/<uuid>/<version>/correo/",
    "/admin/",
]


def make_targets() -> list[str]:
    """Extrae los targets declarados en el Makefile."""
    targets: list[str] = []
    for line in MAKEFILE.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([a-zA-Z0-9_-]+):", line)
        if match and match.group(1) not in targets:
            targets.append(match.group(1))
    return targets


def extras() -> list[str]:
    """Lee los extras declarados en pyproject.toml."""
    data = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    return sorted(data.get("project", {}).get("optional-dependencies", {}))


def env_vars() -> list[str]:
    """Lee los nombres de variables declarados en .env.example."""
    names: list[str] = []
    for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name = stripped.split("=", 1)[0].strip()
        if name and name not in names:
            names.append(name)
    return names


def main() -> int:
    """Compara el documento con la realidad del proyecto."""
    if not DOC.is_file():
        print("Falta docs/COMANDOS.md")
        return 1
    text = DOC.read_text(encoding="utf-8")
    findings: list[str] = []
    for target in make_targets():
        pattern = rf"(?<![\w-])make {re.escape(target)}(?![\w-])"
        if re.search(pattern, text) is None:
            findings.append(f"Falta el target `make {target}`")
    for script in sorted((ROOT / "scripts").iterdir()):
        if (
            script.is_file()
            and script.suffix in {".py", ".sh"}
            and f"scripts/{script.name}" not in text
        ):
            findings.append(f"Falta el script `scripts/{script.name}`")
    for extra in extras():
        if f"--extra {extra}" not in text:
            findings.append(f"Falta el extra `--extra {extra}`")
    for variable in env_vars():
        if variable not in text:
            findings.append(f"Falta la variable `{variable}`")
    for endpoint in EXPECTED_ENDPOINTS:
        if f"`{endpoint}`" not in text:
            findings.append(f"Falta el endpoint `{endpoint}`")

    if findings:
        print("docs/COMANDOS.md está desactualizado:")
        for item in findings:
            print(f"  - {item}")
        return 1
    print("docs/COMANDOS.md cubre targets, scripts, extras, variables y endpoints.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
