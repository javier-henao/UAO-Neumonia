from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "MANUAL_EQUIPO.md"


def test_manual_exists() -> None:
    assert MANUAL.is_file(), "Falta MANUAL_EQUIPO.md en la raíz del repositorio."


def test_manual_has_team_and_update_rule() -> None:
    text = MANUAL.read_text(encoding="utf-8")
    assert "Regla de actualización" in text
    assert "Registro de cambios" in text
    for name in ("Daniela", "Jorge", "Javier"):
        assert name in text


def test_readme_links_to_manual() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "MANUAL_EQUIPO.md" in readme
