from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from django.conf import settings


class ModelUnavailable(RuntimeError):
    """No hay pesos utilizables o TensorFlow no está instalado."""


# Orden verificado del modelo original (argmax): 0 bacteriana, 1 normal, 2 viral.
LABELS = ("bacterial", "normal", "viral")
LABEL_ES = {
    "bacterial": "Neumonía bacteriana",
    "viral": "Neumonía viral",
    "normal": "Sin neumonía",
}


@dataclass(frozen=True)
class ModelInfo:
    path: Path
    version: str
    labels: tuple[str, ...]


def resolve_model_path(path: str | Path | None = None) -> Path:
    return Path(path or settings.ML_MODEL_PATH)


def model_version(path: str | Path | None = None) -> str:
    """Versión corta y estable derivada del contenido del archivo."""
    model_path = resolve_model_path(path)
    digest = hashlib.sha256()
    with open(model_path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"h5-{digest.hexdigest()[:12]}"


def model_exists(path: str | Path | None = None) -> bool:
    return resolve_model_path(path).is_file()


@lru_cache(maxsize=2)
def _load_cached(path_str: str) -> object:
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    try:
        import tensorflow as tf
    except ImportError as exc:  # pragma: no cover - opcional
        raise ModelUnavailable(
            "TensorFlow no está instalado. Ejecuta `uv sync --extra ml`."
        ) from exc

    model_path = Path(path_str)
    if not model_path.is_file():
        raise ModelUnavailable(
            f"No se encontraron los pesos del modelo en {model_path}. "
            "Descárgalos y define ML_MODEL_PATH."
        )
    try:
        return tf.keras.models.load_model(model_path, compile=False)
    except Exception as exc:  # pragma: no cover - depende del artefacto
        raise ModelUnavailable(f"El modelo no pudo cargarse: {exc}") from exc


def load_model(path: str | Path | None = None):
    model_path = resolve_model_path(path)
    if not model_path.is_file():
        raise ModelUnavailable(
            f"No se encontraron los pesos del modelo en {model_path}. "
            "Consulta docs/modelo.md para obtenerlos."
        )
    return _load_cached(str(model_path.resolve()))


def model_info(path: str | Path | None = None) -> ModelInfo:
    model_path = resolve_model_path(path)
    return ModelInfo(
        path=model_path,
        version=model_version(model_path) if model_path.is_file() else "sin-pesos",
        labels=LABELS,
    )


def clear_cache() -> None:
    """Utilidad para pruebas: olvida los modelos cargados."""
    _load_cached.cache_clear()
