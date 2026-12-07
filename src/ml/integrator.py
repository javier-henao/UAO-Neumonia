from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from src.ml import load_model as model_loader
from src.ml.grad_cam import (
    DEFAULT_LAYER,
    GradCAMError,
    make_gradcam_heatmap,
    overlay_heatmap,
    saliency_heatmap,
)
from src.ml.preprocess_img import display_image, preprocess_image
from src.ml.read_img import read_image

DEMO_VERSION = "demo-heuristica-0.1"


@dataclass(frozen=True)
class Prediction:
    label: str
    probability: float
    scores: dict[str, float]
    heatmap: np.ndarray
    overlay: np.ndarray
    mode: str
    model_version: str
    explanation_kind: str
    elapsed_seconds: float = 0.0
    warnings: tuple[str, ...] = field(default_factory=tuple)

    @property
    def label_display(self) -> str:
        return model_loader.LABEL_ES.get(self.label, self.label)

    @property
    def probability_percent(self) -> str:
        return f"{self.probability * 100:.1f}%"

    @property
    def is_demo(self) -> bool:
        return self.mode == "demo"

    @property
    def explanation_label(self) -> str:
        return "Mapa de referencia (modo demo)" if self.is_demo else "Grad-CAM"


def softmax(values: dict[str, float]) -> dict[str, float]:
    finite = {key: (value if math.isfinite(value) else 0.0) for key, value in values.items()}
    peak = max(finite.values()) if finite else 0.0
    exponentials = {key: math.exp(value - peak) for key, value in finite.items()}
    total = sum(exponentials.values()) or 1.0
    return {key: round(value / total, 6) for key, value in exponentials.items()}


def _demo_scores(array: np.ndarray) -> dict[str, float]:
    """Heurística determinista y documentada para la demo educativa.

    No sustituye al modelo: convierte rasgos simples de la radiografía en una
    distribución de probabilidad estable, de modo que la aplicación pueda
    probarse de extremo a extremo sin pesos entrenados.
    """
    gray = display_image(array, size=192).astype(np.float32).mean(axis=-1) / 255.0
    height, width = gray.shape
    center = gray[height // 4 : 3 * height // 4, width // 4 : 3 * width // 4]
    border_mask = np.ones_like(gray, dtype=bool)
    border_mask[height // 4 : 3 * height // 4, width // 4 : 3 * width // 4] = False
    border = gray[border_mask]

    center_mean = float(center.mean()) if center.size else 0.0
    border_mean = float(border.mean()) if border.size else 0.0
    contrast = float(gray.std())
    focus = max(0.0, center_mean - border_mean)

    return {
        "bacterial": 1.4 * focus + 0.9 * (1.0 - center_mean),
        "viral": 1.1 * contrast + 0.7 * (1.0 - border_mean),
        "normal": 1.2 * center_mean + 0.5 * (1.0 - contrast),
    }


class DemoPredictor:
    """Predictor heurístico para desarrollo, pruebas y demostración docente."""

    mode = "demo"
    version = DEMO_VERSION
    explanation_kind = "reference"

    def predict(self, array: np.ndarray) -> Prediction:
        started = time.perf_counter()
        scores = softmax(_demo_scores(array))
        label = max(scores.items(), key=lambda item: item[1])[0]
        heatmap = saliency_heatmap(array)
        overlay = overlay_heatmap(array, heatmap)
        return Prediction(
            label=label,
            probability=scores[label],
            scores=scores,
            heatmap=heatmap,
            overlay=overlay,
            mode=self.mode,
            model_version=self.version,
            explanation_kind=self.explanation_kind,
            elapsed_seconds=time.perf_counter() - started,
            warnings=(
                "Resultados generados en modo demostración: no provienen de un "
                "modelo clínico validado y no deben usarse para tomar decisiones médicas.",
            ),
        )


class TensorFlowPredictor:
    """Inferencia real con el modelo .h5 y Grad-CAM."""

    mode = "model"
    explanation_kind = "grad-cam"

    def __init__(self, model_path: str | Path | None = None, layer_name: str = DEFAULT_LAYER):
        self.model_path = model_path
        self.layer_name = layer_name
        self._model = None

    @property
    def version(self) -> str:
        try:
            return model_loader.model_version(self.model_path)
        except OSError:  # pragma: no cover - archivo ausente
            return "sin-pesos"

    @property
    def model(self):
        if self._model is None:
            self._model = model_loader.load_model(self.model_path)
        return self._model

    def predict(self, array: np.ndarray) -> Prediction:
        started = time.perf_counter()
        batch = preprocess_image(array)
        model = self.model
        raw = np.asarray(model.predict(batch, verbose=0))[0]
        labels = list(model_loader.LABELS)
        scores = {
            label: float(raw[index]) if index < len(raw) else 0.0
            for index, label in enumerate(labels)
        }
        total = sum(max(value, 0.0) for value in scores.values()) or 1.0
        scores = {key: round(max(value, 0.0) / total, 6) for key, value in scores.items()}
        label = max(scores.items(), key=lambda item: item[1])[0]

        try:
            heatmap = make_gradcam_heatmap(batch, model, layer_name=self.layer_name)
            overlay = overlay_heatmap(array, heatmap)
            warnings: tuple[str, ...] = ()
        except GradCAMError as exc:
            heatmap = saliency_heatmap(array)
            overlay = overlay_heatmap(array, heatmap)
            warnings = (f"Grad-CAM no disponible ({exc}); se muestra un mapa de referencia.",)

        return Prediction(
            label=label,
            probability=scores[label],
            scores=scores,
            heatmap=heatmap,
            overlay=overlay,
            mode=self.mode,
            model_version=self.version,
            explanation_kind=self.explanation_kind,
            elapsed_seconds=time.perf_counter() - started,
            warnings=warnings,
        )


def get_predictor():
    """Selecciona el predictor según configuración y disponibilidad de pesos."""
    from django.conf import settings

    if getattr(settings, "ML_DEMO_MODE", True):
        return DemoPredictor()
    if not model_loader.model_exists():
        raise model_loader.ModelUnavailable(
            "ML_DEMO_MODE está desactivado pero no hay pesos del modelo. "
            "Define ML_MODEL_PATH o activa ML_DEMO_MODE."
        )
    return TensorFlowPredictor()


def analyze(array: np.ndarray) -> Prediction:
    return get_predictor().predict(array)


def analyze_path(path: str | Path) -> tuple[Prediction, object]:
    loaded = read_image(path)
    return analyze(loaded.array), loaded
