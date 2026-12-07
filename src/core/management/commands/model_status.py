"""Diagnóstico del modelo de inferencia.

Uso:
    uv run python manage.py model_status
    uv run python manage.py model_status --predict ruta/radiografia.dcm
"""

from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from src.ml.load_model import (
    LABELS,
    ModelUnavailable,
    load_model,
    model_exists,
    model_info,
)


class Command(BaseCommand):
    help = "Verifica el artefacto .h5, su versión y, opcionalmente, una predicción."

    def add_arguments(self, parser):
        parser.add_argument(
            "--predict",
            metavar="RUTA",
            help="Radiografía DICOM/JPEG/PNG para ejecutar una predicción de humo.",
        )

    def handle(self, *args, **options):
        self.stdout.write(f"Modo demo: {settings.ML_DEMO_MODE}")
        self.stdout.write(f"Ruta configurada: {settings.ML_MODEL_PATH}")

        if not model_exists():
            self.stdout.write(self.style.WARNING("No hay pesos del modelo en la ruta indicada."))
            self.stdout.write("Coloca conv_MLP_84.h5 en artifacts/model/ o define ML_MODEL_PATH.")
            self.stdout.write("La app seguirá en modo demostración si ML_DEMO_MODE=True.")
            return

        info = model_info()
        size_mb = Path(info.path).stat().st_size / (1024 * 1024)
        self.stdout.write(self.style.SUCCESS(f"Modelo encontrado: {info.path}"))
        self.stdout.write(f"Tamaño: {size_mb:.1f} MB")
        self.stdout.write(f"Versión: {info.version}")
        self.stdout.write(f"Clases: {', '.join(LABELS)}")

        try:
            model = load_model()
        except ModelUnavailable as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(f"Entrada: {model.input_shape}")
        self.stdout.write(f"Salida: {model.output_shape}")
        layer_names = {layer.name for layer in model.layers}
        if "conv10_thisone" in layer_names:
            self.stdout.write(self.style.SUCCESS("Capa Grad-CAM presente: conv10_thisone"))
        else:
            self.stdout.write(
                self.style.WARNING("No se encontró conv10_thisone; Grad-CAM fallará.")
            )

        predict_path = options.get("predict")
        if not predict_path:
            return

        from src.ml.integrator import analyze
        from src.ml.read_img import read_image

        path = Path(predict_path)
        if not path.is_file():
            raise CommandError(f"No existe el archivo: {path}")

        loaded = read_image(path)
        prediction = analyze(loaded.array)
        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING("Predicción de humo"))
        self.stdout.write(f"Archivo: {path.name} ({loaded.modality})")
        self.stdout.write(f"Clase: {prediction.label_display}")
        self.stdout.write(f"Probabilidad: {prediction.probability_percent}")
        self.stdout.write(f"Modo: {prediction.mode}")
        self.stdout.write(f"Versión: {prediction.model_version}")
        for label, score in prediction.scores.items():
            self.stdout.write(f"  {label}: {score * 100:.2f}%")
