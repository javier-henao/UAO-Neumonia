from __future__ import annotations

import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from src.patients.models import Patient


def study_upload_path(instance: Study, filename: str) -> str:
    """Ruta privada y no adivinable para la imagen original."""
    suffix = Path(filename).suffix.lower()
    return f"studies/{instance.patient.cedula}/{instance.pk}/original{suffix}"


def heatmap_upload_path(instance: Study, filename: str) -> str:
    return f"studies/{instance.patient.cedula}/{instance.pk}/heatmap{suffix_or_png(filename)}"


def suffix_or_png(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    return suffix if suffix in {".png", ".jpg", ".jpeg"} else ".png"


class Study(models.Model):
    """Estudio radiográfico con su inferencia y revisión profesional."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Creado"
        PROCESSED = "processed", "Procesado"
        PUBLISHED = "published", "Informe publicado"
        ARCHIVED = "archived", "Archivado"

    class Prediction(models.TextChoices):
        BACTERIAL = "bacterial", "Neumonía bacteriana"
        VIRAL = "viral", "Neumonía viral"
        NORMAL = "normal", "Sin neumonía"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        Patient,
        on_delete=models.PROTECT,
        related_name="studies",
        verbose_name="paciente",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="studies_created",
        verbose_name="registrado por",
    )
    study_date = models.DateField("fecha del estudio", default=timezone.localdate)
    created_at = models.DateTimeField("creado", auto_now_add=True)
    updated_at = models.DateTimeField("actualizado", auto_now=True)

    status = models.CharField("estado", max_length=16, choices=Status.choices, default=Status.DRAFT)
    original_image = models.FileField(
        "radiografía original", upload_to=study_upload_path, max_length=255
    )
    heatmap_image = models.ImageField(
        "mapa de calor", upload_to=heatmap_upload_path, blank=True, max_length=255
    )
    image_sha256 = models.CharField("huella de la imagen", max_length=64, blank=True)

    prediction = models.CharField(
        "clase predicha", max_length=16, choices=Prediction.choices, blank=True
    )
    probability = models.FloatField("probabilidad", null=True, blank=True)
    model_version = models.CharField("versión del modelo", max_length=80, blank=True)
    predictor_mode = models.CharField("modo de inferencia", max_length=20, blank=True)
    inference_seconds = models.FloatField("segundos de inferencia", null=True, blank=True)

    professional_impression = models.TextField("impresión diagnóstica", blank=True)
    recommendations = models.TextField("recomendaciones", blank=True)
    notes = models.TextField("observaciones", blank=True)
    published_at = models.DateTimeField("publicado", null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="studies_published",
        verbose_name="publicado por",
    )

    class Meta:
        verbose_name = "estudio"
        verbose_name_plural = "estudios"
        ordering = ["-study_date", "-created_at"]
        indexes = [
            models.Index(fields=["patient", "-study_date"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self) -> str:
        return f"Estudio {self.pk} — {self.patient.full_name}"

    def get_absolute_url(self) -> str:
        return reverse("studies:detail", args=[self.pk])

    @property
    def is_published(self) -> bool:
        return self.status == self.Status.PUBLISHED and self.published_at is not None

    @property
    def probability_percent(self) -> str:
        if self.probability is None:
            return "—"
        return f"{self.probability * 100:.1f}%"

    @property
    def heatmap_available(self) -> bool:
        return bool(self.heatmap_image)

    @property
    def is_demo(self) -> bool:
        return self.predictor_mode == "demo"

    @property
    def report_title(self) -> str:
        return f"Informe clínico {self.patient.cedula}"

    def can_be_viewed_by(self, user) -> bool:
        if not user.is_authenticated:
            return False
        if user.is_doctor:
            return True
        return (
            user.is_patient
            and hasattr(user, "patient_profile")
            and user.patient_profile.pk == self.patient_id
            and self.is_published
        )


class StudyEvent(models.Model):
    """Bitácora inmutable de acciones sobre un estudio (ASUM-DM)."""

    class Kind(models.TextChoices):
        CREATED = "created", "Estudio creado"
        PROCESSED = "processed", "Inferencia ejecutada"
        VIEWED = "viewed", "Estudio consultado"
        PUBLISHED = "published", "Informe publicado"
        GENERATED = "generated", "Informe generado"
        DOWNLOADED = "downloaded", "PDF descargado"
        REPRINTED = "reprinted", "PDF reimpreso"
        EMAILED = "emailed", "PDF enviado por correo"
        ACCESS_DENIED = "access_denied", "Acceso denegado"

    study = models.ForeignKey(
        Study, on_delete=models.CASCADE, related_name="events", verbose_name="estudio"
    )
    kind = models.CharField("evento", max_length=20, choices=Kind.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="responsable",
    )
    detail = models.JSONField("detalle", default=dict, blank=True)
    ip_address = models.GenericIPAddressField("dirección IP", null=True, blank=True)
    user_agent = models.CharField("agente de usuario", max_length=255, blank=True)
    created_at = models.DateTimeField("fecha", auto_now_add=True)

    class Meta:
        verbose_name = "evento de estudio"
        verbose_name_plural = "eventos de estudio"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["study", "-created_at"])]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} — {self.study_id}"

    @property
    def actor_label(self) -> str:
        if not self.actor:
            return "Sistema"
        if self.study.patient.user_id and self.study.patient.user_id == self.actor_id:
            return "Portal del paciente"
        return self.actor.display_name
