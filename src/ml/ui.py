"""Adaptador de presentación del pipeline de IA.

Mantiene la sexta responsabilidad del curso separada de la inferencia: traduce
el resultado técnico a etiquetas y avisos que la interfaz puede mostrar sin
conocer detalles de TensorFlow, OpenCV o del modelo.
"""

from __future__ import annotations

from typing import Protocol

from src.ml.load_model import LABEL_ES


class StudyLike(Protocol):
    prediction: str
    probability: float | None
    predictor_mode: str
    model_version: str


def mode_label(predictor_mode: str) -> str:
    if predictor_mode == "demo":
        return "Demostración"
    if predictor_mode == "model":
        return "Modelo entrenado"
    return "Sin procesar"


def explanation_label(predictor_mode: str) -> str:
    if predictor_mode == "demo":
        return "Mapa de referencia (modo demo)"
    if predictor_mode == "model":
        return "Grad-CAM"
    return "Sin mapa"


def build_presentation(
    *,
    prediction: str,
    probability: float | None,
    predictor_mode: str,
    model_version: str,
) -> dict[str, object]:
    label = LABEL_ES.get(prediction, "")
    percent = f"{probability * 100:.1f}%" if probability is not None else "—"
    return {
        "label": label or "Sin resultado",
        "probability": percent,
        "mode": mode_label(predictor_mode),
        "explanation": explanation_label(predictor_mode),
        "model_version": model_version or "No registrada",
        "is_demo": predictor_mode == "demo",
        "warning": (
            "Resultado de demostración: no proviene de un modelo clínico validado."
            if predictor_mode == "demo"
            else ""
        ),
    }


def from_study(study: StudyLike) -> dict[str, object]:
    return build_presentation(
        prediction=study.prediction,
        probability=study.probability,
        predictor_mode=study.predictor_mode,
        model_version=study.model_version,
    )
