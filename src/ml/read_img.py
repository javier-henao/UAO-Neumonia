from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np

try:  # pragma: no cover - dependencia opcional en tiempo de import
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None  # type: ignore[assignment]


class ImageReadError(Exception):
    """La imagen no pudo leerse o no tiene un formato soportado."""


@dataclass(frozen=True)
class LoadedImage:
    array: np.ndarray
    modality: str
    source_name: str
    sha256: str


SUPPORTED_EXTENSIONS = {".dcm", ".dicom", ".jpg", ".jpeg", ".png"}


def sha256_of_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_cv2():
    if cv2 is None:  # pragma: no cover
        raise ImageReadError("OpenCV no está instalado; ejecuta `uv sync`.")
    return cv2


def _to_uint8_rgb(array: np.ndarray) -> np.ndarray:
    """Normaliza cualquier arreglo numérico a RGB uint8 sin perder contraste."""
    data = np.asarray(array, dtype=np.float32)
    if data.ndim == 3 and data.shape[2] >= 3:
        data = data[:, :, :3]
    elif data.ndim == 2:
        data = np.stack([data, data, data], axis=-1)
    else:
        raise ImageReadError("La imagen debe ser 2D o tener tres canales de color.")

    minimum = float(np.nanmin(data))
    maximum = float(np.nanmax(data))
    if not np.isfinite(minimum) or not np.isfinite(maximum) or maximum <= minimum:
        return np.zeros((*data.shape[:2], 3), dtype=np.uint8)
    scaled = (data - minimum) / (maximum - minimum) * 255.0
    return np.clip(scaled, 0, 255).astype(np.uint8)


def read_dicom(path: str | Path) -> np.ndarray:
    try:
        import pydicom
        from pydicom.errors import InvalidDicomError
    except ImportError as exc:  # pragma: no cover
        raise ImageReadError("pydicom no está instalado.") from exc

    try:
        dataset = pydicom.dcmread(str(path), force=False)
        pixels = dataset.pixel_array
    except (InvalidDicomError, AttributeError, ValueError, OSError) as exc:
        raise ImageReadError("El archivo DICOM no es válido o no contiene píxeles.") from exc

    if pixels.ndim == 3:
        # Secuencias multifotograma: se analiza el primer fotograma.
        pixels = pixels[0]

    slope = float(getattr(dataset, "RescaleSlope", 1) or 1)
    intercept = float(getattr(dataset, "RescaleIntercept", 0) or 0)
    pixels = pixels.astype(np.float32) * slope + intercept

    photometric = str(getattr(dataset, "PhotometricInterpretation", "")).upper()
    rgb = _to_uint8_rgb(pixels)
    if photometric == "MONOCHROME1":
        rgb = 255 - rgb
    return rgb


def read_jpeg(path: str | Path) -> np.ndarray:
    cv = _require_cv2()
    raw = cv.imread(str(path), cv.IMREAD_COLOR)
    if raw is None:
        raise ImageReadError("No fue posible abrir la imagen. Verifica el archivo.")
    return cv.cvtColor(raw, cv.COLOR_BGR2RGB)


def read_image(path: str | Path) -> LoadedImage:
    """Lee DICOM, JPEG o PNG y devuelve un arreglo RGB uint8 homogéneo."""
    file_path = Path(path)
    if not file_path.exists():
        raise ImageReadError("El archivo no existe.")
    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ImageReadError(
            f"Formato no soportado ({suffix or 'sin extensión'}). Usa DICOM, JPEG o PNG."
        )

    if suffix in {".dcm", ".dicom"}:
        array = read_dicom(file_path)
        modality = "DICOM"
    else:
        array = read_jpeg(file_path)
        modality = "JPEG/PNG"

    return LoadedImage(
        array=array,
        modality=modality,
        source_name=file_path.name,
        sha256=sha256_of_file(file_path),
    )
