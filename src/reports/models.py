from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone

from src.studies.models import Study


def report_upload_path(instance: ClinicalReport, filename: str) -> str:
    return (
        f"reports/{instance.study.patient.cedula}/{instance.study_id}/"
        f"informe-v{instance.version}.pdf"
    )


class ClinicalReport(models.Model):
    """PDF clínico versionado. Cada reimpresión conserva su propia versión."""

    study = models.ForeignKey(
        Study, on_delete=models.PROTECT, related_name="reports", verbose_name="estudio"
    )
    version = models.PositiveIntegerField("versión")
    pdf_file = models.FileField("archivo PDF", upload_to=report_upload_path, max_length=255)
    sha256 = models.CharField("huella del PDF", max_length=64)
    title = models.CharField("título", max_length=160)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reports_created",
        verbose_name="generado por",
    )
    created_at = models.DateTimeField("generado", auto_now_add=True)
    emailed_at = models.DateTimeField("último envío", null=True, blank=True)

    class Meta:
        verbose_name = "informe clínico"
        verbose_name_plural = "informes clínicos"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["study", "version"], name="unique_report_version_per_study"
            )
        ]

    def __str__(self) -> str:
        return f"{self.title} — v{self.version}"

    @property
    def filename(self) -> str:
        return Path(self.pdf_file.name).name

    @property
    def download_filename(self) -> str:
        return f"{self.study.patient.cedula}.pdf"


class EmailDelivery(models.Model):
    """Registro de cada intento de envío del informe al paciente."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        SENT = "sent", "Enviado"
        SIMULATED = "simulated", "Simulado (consola)"
        FAILED = "failed", "Fallido"

    report = models.ForeignKey(
        ClinicalReport,
        on_delete=models.CASCADE,
        related_name="deliveries",
        verbose_name="informe",
    )
    recipient = models.EmailField("destinatario")
    status = models.CharField(
        "estado", max_length=12, choices=Status.choices, default=Status.PENDING
    )
    error = models.TextField("error", blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="email_deliveries",
        verbose_name="solicitado por",
    )
    created_at = models.DateTimeField("solicitado", auto_now_add=True)
    sent_at = models.DateTimeField("enviado", null=True, blank=True)

    class Meta:
        verbose_name = "envío de correo"
        verbose_name_plural = "envíos de correo"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.recipient} — {self.get_status_display()}"

    def mark_sent(self) -> None:
        self.status = self.Status.SENT
        self.sent_at = timezone.now()
        self.error = ""
        self.save(update_fields=["status", "sent_at", "error"])

    def mark_failed(self, message: str) -> None:
        self.status = self.Status.FAILED
        self.error = message[:2000]
        self.save(update_fields=["status", "error"])
