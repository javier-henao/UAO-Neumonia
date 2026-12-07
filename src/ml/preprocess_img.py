from __future__ import annotations

import numpy as np

try:  # pragma: no cover
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None  # type: ignore[assignment]

IMAGE_SIZE = 512
CLAHE_CLIP_LIMIT = 2.0
CLAHE_TILE_GRID = (4, 4)


class PreprocessError(ValueError):
    """El arreglo de entrada no cumple el contrato del pipeline."""


def _require_cv2():
    if cv2 is None:  # pragma: no cover
        raise PreprocessError("OpenCV no está instalado; ejecuta `uv sync`.")
    return cv2


def _validate_array(array) -> np.ndarray:
    """Valida el contrato antes de tocar OpenCV.

    Evita que NaN, infinitos, arreglos vacíos o tipos no numéricos lleguen al
    modelo y produzcan errores silenciosos o un tensor que parece válido.
    """
    if array is None:
        raise PreprocessError("La imagen de entrada es obligatoria.")
    data = np.asarray(array)
    if data.size == 0:
        raise PreprocessError("La imagen está vacía o no tiene dimensiones utilizables.")
    if data.ndim not in (2, 3) or (data.ndim == 3 and data.shape[2] == 0):
        raise PreprocessError("Se esperaba una imagen 2D o RGB de tres canales.")
    if not np.issubdtype(data.dtype, np.number):
        raise PreprocessError("La imagen debe contener valores numéricos.")
    if not np.isfinite(data).all():
        raise PreprocessError("La imagen contiene NaN o infinitos; no se puede preprocesar.")
    return data


def to_grayscale(array: np.ndarray) -> np.ndarray:
    data = np.asarray(array)
    if data.ndim == 2:
        return data.astype(np.uint8, copy=False)
    if data.ndim == 3 and data.shape[2] == 1:
        return data[:, :, 0].astype(np.uint8, copy=False)
    if data.ndim == 3 and data.shape[2] >= 3:
        cv = _require_cv2()
        rgb = data[:, :, :3].astype(np.uint8, copy=False)
        return cv.cvtColor(rgb, cv.COLOR_RGB2GRAY)
    raise PreprocessError("Se esperaba una imagen 2D o RGB de tres canales.")


def resize(
    array: np.ndarray, size: int = IMAGE_SIZE, interpolation: int | None = None
) -> np.ndarray:
    if size <= 0:
        raise PreprocessError("El tamaño de salida debe ser positivo.")
    data = _validate_array(array)
    cv = _require_cv2()
    method = cv.INTER_LINEAR if interpolation is None else interpolation
    return cv.resize(data, (size, size), interpolation=method)


def resize_for_display(array: np.ndarray, size: int = IMAGE_SIZE) -> np.ndarray:
    cv = _require_cv2()
    return resize(array, size=size, interpolation=cv.INTER_AREA)


def apply_clahe(gray: np.ndarray) -> np.ndarray:
    cv = _require_cv2()
    clahe = cv.createCLAHE(clipLimit=CLAHE_CLIP_LIMIT, tileGridSize=CLAHE_TILE_GRID)
    return clahe.apply(gray)


def preprocess_image(array: np.ndarray, size: int = IMAGE_SIZE) -> np.ndarray:
    """Pipeline del curso: resize, gris, CLAHE, normalización y batch.

    Contrato de salida: ``(1, size, size, 1)`` float32 en ``[0, 1]``.
    """
    if array is None:
        raise PreprocessError("La imagen de entrada es obligatoria.")
    data = _validate_array(array)
    resized = resize(data, size=size)
    gray = to_grayscale(resized)
    enhanced = apply_clahe(gray)
    normalized = enhanced.astype(np.float32) / 255.0
    normalized = np.clip(normalized, 0.0, 1.0)
    expanded = np.expand_dims(normalized, axis=-1)
    return np.expand_dims(expanded, axis=0)


def display_image(array: np.ndarray, size: int = IMAGE_SIZE) -> np.ndarray:
    """Versión uint8 RGB para guardar o mostrar sin alterar el pipeline."""
    resized = resize_for_display(np.asarray(array), size=size)
    if resized.ndim == 2:
        return np.stack([resized, resized, resized], axis=-1)
    return resized[:, :, :3]
