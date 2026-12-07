from __future__ import annotations

import io
import logging
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from PIL import Image

from src.ml.integrator import analyze
from src.ml.load_model import ModelUnavailable
from src.ml.preprocess_img import PreprocessError
from src.ml.read_img import ImageReadError, read_image
from src.studies.models import Study, StudyEvent

logger = logging.getLogger(__name__)


class StudyError(Exception):
    """Error de negocio al crear o procesar un estudio."""


class InvalidUpload(StudyError):
    """El archivo no cumple extensión o tamaño permitidos."""


class StudyAlreadyPublished(StudyError):
    """El estudio ya fue publicado y no admite cambios de inferencia."""


def validate_upload(uploaded_file) -> str:
    if uploaded_file is None:
        raise InvalidUpload("Selecciona una radiografía en formato DICOM, JPEG o PNG.")
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix not in settings.ML_ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(settings.ML_ALLOWED_EXTENSIONS))
        raise InvalidUpload(f"Formato no permitido. Formatos válidos: {allowed}.")
    if uploaded_file.size > settings.ML_MAX_UPLOAD_BYTES:
        limit_mb = settings.ML_MAX_UPLOAD_BYTES // (1024 * 1024)
        raise InvalidUpload(f"El archivo supera el límite de {limit_mb} MB.")
    if uploaded_file.size == 0:
        raise InvalidUpload("El archivo está vacío.")
    return suffix


def record_event(study: Study, kind: str, *, actor=None, request=None, detail=None):
    ip_address = None
    user_agent = ""
    if request is not None:
        ip_address = _client_ip(request)
        user_agent = (request.META.get("HTTP_USER_AGENT") or "")[:255]
    return StudyEvent.objects.create(
        study=study,
        kind=kind,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        detail=detail or {},
        ip_address=ip_address,
        user_agent=user_agent,
    )


def _client_ip(request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        candidate = forwarded.split(",")[0].strip()
        if candidate:
            return candidate
    return request.META.get("REMOTE_ADDR") or None


@transaction.atomic
def create_study(*, patient, user, uploaded_file, study_date=None) -> Study:
    validate_upload(uploaded_file)
    study = Study(
        patient=patient,
        created_by=user,
        study_date=study_date or timezone.localdate(),
        original_image=uploaded_file,
        status=Study.Status.DRAFT,
    )
    study.save()
    record_event(
        study, StudyEvent.Kind.CREATED, actor=user, detail={"filename": uploaded_file.name}
    )
    try:
        process_study(study, user)
    except (ImageReadError, StudyError, OSError, ModelUnavailable, PreprocessError) as exc:
        logger.warning("Estudio %s sin procesar: %s", study.pk, exc)
        study.notes = f"Error de procesamiento: {exc}"[:2000]
        study.save(update_fields=["notes"])
    return study


def process_study(study: Study, user=None) -> Study:
    if study.is_published:
        raise StudyAlreadyPublished(
            "Un estudio publicado no se reprocesa sin crear una nueva versión."
        )
    loaded = read_image(study.original_image.path)
    prediction = analyze(loaded.array)

    buffer = io.BytesIO()
    Image.fromarray(prediction.overlay).save(buffer, format="PNG", optimize=True)
    buffer.seek(0)

    study.image_sha256 = loaded.sha256
    study.prediction = prediction.label
    study.probability = prediction.probability
    study.model_version = prediction.model_version
    study.predictor_mode = prediction.mode
    study.inference_seconds = round(prediction.elapsed_seconds, 3)
    if study.heatmap_image:
        study.heatmap_image.delete(save=False)
    study.heatmap_image.save(f"heatmap-{study.pk}.png", ContentFile(buffer.read()), save=False)
    study.status = Study.Status.PROCESSED
    study.save(
        update_fields=[
            "image_sha256",
            "prediction",
            "probability",
            "model_version",
            "predictor_mode",
            "inference_seconds",
            "heatmap_image",
            "status",
            "updated_at",
        ]
    )
    record_event(
        study,
        StudyEvent.Kind.PROCESSED,
        actor=user,
        detail={
            "mode": prediction.mode,
            "model_version": prediction.model_version,
            "label": prediction.label,
            "probability": round(prediction.probability, 6),
            "explanation": prediction.explanation_kind,
            "warnings": list(prediction.warnings),
        },
    )
    return study


@transaction.atomic
def publish_study(
    study: Study,
    *,
    user,
    professional_impression: str,
    recommendations: str,
    request=None,
) -> Study:
    if not study.prediction and study.status == Study.Status.DRAFT:
        raise StudyError("Procesa el estudio antes de publicar el informe.")
    if not professional_impression.strip():
        raise StudyError("La impresión diagnóstica del profesional es obligatoria.")
    if not recommendations.strip():
        raise StudyError("Las recomendaciones para el paciente son obligatorias.")

    study.professional_impression = professional_impression.strip()
    study.recommendations = recommendations.strip()
    study.status = Study.Status.PUBLISHED
    study.published_at = timezone.now()
    study.published_by = user
    study.save(
        update_fields=[
            "professional_impression",
            "recommendations",
            "status",
            "published_at",
            "published_by",
            "updated_at",
        ]
    )
    record_event(study, StudyEvent.Kind.PUBLISHED, actor=user, request=request)
    return study
