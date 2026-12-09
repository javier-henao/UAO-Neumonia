from __future__ import annotations

import hashlib
import logging

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils import timezone

from src.reports.models import ClinicalReport, EmailDelivery
from src.reports.pdf import build_report_pdf, report_filename
from src.studies.models import Study, StudyEvent
from src.studies.services import record_event

logger = logging.getLogger(__name__)


class ReportError(Exception):
    """No fue posible generar o enviar el informe."""


class EmailNotAllowed(ReportError):
    """El paciente no autorizó el envío o no tiene correo registrado."""


@transaction.atomic
def generate_report(study: Study, *, user, request=None, reprint: bool = False) -> ClinicalReport:
    if not study.is_published:
        raise ReportError("Publica el estudio antes de generar el informe en PDF.")
    pdf_bytes = build_report_pdf(study)
    last_version = study.reports.order_by("-version").values_list("version", flat=True).first()
    version = (last_version or 0) + 1
    report = ClinicalReport(
        study=study,
        version=version,
        title=study.report_title,
        sha256=hashlib.sha256(pdf_bytes).hexdigest(),
        created_by=user,
    )
    report.pdf_file.save(report_filename(study), ContentFile(pdf_bytes), save=False)
    report.save()
    record_event(
        study,
        StudyEvent.Kind.REPRINTED if reprint else StudyEvent.Kind.GENERATED,
        actor=user,
        request=request,
        detail={"version": version, "sha256": report.sha256, "filename": report_filename(study)},
    )
    return report


def can_email(report: ClinicalReport) -> tuple[bool, str]:
    patient = report.study.patient
    if not patient.email:
        return False, "El paciente no tiene correo registrado."
    if not patient.consent_email:
        return False, "El paciente no autorizó el envío de informes por correo."
    return True, ""


def email_backend_is_console() -> bool:
    """True cuando Django imprime el correo en consola en lugar de enviarlo."""
    return settings.EMAIL_BACKEND.endswith("console.EmailBackend")


def send_report_email(report: ClinicalReport, *, user, request=None) -> EmailDelivery:
    allowed, reason = can_email(report)
    if not allowed:
        raise EmailNotAllowed(reason)
    patient = report.study.patient
    delivery = EmailDelivery.objects.create(
        report=report,
        recipient=patient.email,
        created_by=user,
        status=EmailDelivery.Status.PENDING,
    )
    message = EmailMessage(
        subject=f"Informe clínico {patient.cedula} - UAO Neumonía",
        body=(
            f"Hola {patient.first_name},\n\n"
            "Adjuntamos el informe clínico educativo generado a partir de tu estudio "
            f"radiográfico del {report.study.study_date:%d/%m/%Y}.\n\n"
            "Recuerda que este documento es un apoyo educativo y no reemplaza la "
            "valoración de un profesional de la salud. Si tienes síntomas respiratorios, "
            "busca atención médica.\n\n"
            "Grupo de Desarrollo de Proyectos de Inteligencia Artificial\n"
            "Universidad Autónoma de Occidente\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[patient.email],
    )
    with report.pdf_file.open("rb") as handle:
        pdf_bytes = handle.read()
    message.attach(report.download_filename, pdf_bytes, "application/pdf")
    try:
        message.send(fail_silently=False)
    except Exception as exc:  # pragma: no cover - depende del servidor de correo
        logger.warning("Fallo al enviar informe %s: %s", report.pk, exc)
        delivery.mark_failed(str(exc))
        record_event(
            report.study,
            StudyEvent.Kind.EMAILED,
            actor=user,
            request=request,
            detail={"status": "failed", "recipient": patient.email, "error": str(exc)[:400]},
        )
        raise ReportError("No fue posible enviar el correo. Revisa la configuración SMTP.") from exc

    if email_backend_is_console():
        delivery.status = EmailDelivery.Status.SIMULATED
        delivery.sent_at = timezone.now()
        delivery.save(update_fields=["status", "sent_at"])
        record_event(
            report.study,
            StudyEvent.Kind.EMAILED,
            actor=user,
            request=request,
            detail={
                "status": "simulated",
                "recipient": patient.email,
                "report_version": report.version,
            },
        )
        return delivery

    delivery.mark_sent()
    report.emailed_at = timezone.now()
    report.save(update_fields=["emailed_at"])
    record_event(
        report.study,
        StudyEvent.Kind.EMAILED,
        actor=user,
        request=request,
        detail={"status": "sent", "recipient": patient.email, "report_version": report.version},
    )
    return delivery
