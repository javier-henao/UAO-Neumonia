from __future__ import annotations

import io

import pytest
from django.core import mail
from django.db import IntegrityError, transaction
from django.urls import reverse

from src.reports import services
from src.reports.forms import EmailReportForm
from src.reports.models import ClinicalReport, EmailDelivery, report_upload_path
from src.reports.pdf import build_report_pdf, report_filename
from src.studies.models import StudyEvent

pytestmark = pytest.mark.django_db


class TestReportModel:
    def test_str(self, clinical_report):
        assert "v1" in str(clinical_report)

    def test_filename(self, clinical_report):
        assert clinical_report.filename.endswith(".pdf")

    def test_download_filename_uses_cedula(self, clinical_report):
        assert clinical_report.download_filename == "10000001.pdf"

    def test_upload_path_uses_version(self, clinical_report):
        path = report_upload_path(clinical_report, "x.pdf")
        assert f"informe-v{clinical_report.version}.pdf" in path
        assert clinical_report.study.patient.cedula in path

    def test_unique_version_per_study(self, clinical_report):
        with pytest.raises(IntegrityError), transaction.atomic():
            ClinicalReport.objects.create(
                study=clinical_report.study,
                version=clinical_report.version,
                pdf_file="reports/x.pdf",
                sha256="0" * 64,
                title="Duplicado",
                created_by=clinical_report.created_by,
            )


class TestEmailDelivery:
    def test_mark_sent(self, clinical_report):
        delivery = EmailDelivery.objects.create(
            report=clinical_report, recipient="laura@example.com"
        )
        delivery.mark_sent()
        delivery.refresh_from_db()
        assert delivery.status == EmailDelivery.Status.SENT
        assert delivery.sent_at is not None
        assert delivery.error == ""

    def test_mark_failed(self, clinical_report):
        delivery = EmailDelivery.objects.create(
            report=clinical_report, recipient="laura@example.com"
        )
        delivery.mark_failed("SMTP caído")
        delivery.refresh_from_db()
        assert delivery.status == EmailDelivery.Status.FAILED
        assert "SMTP" in delivery.error


class TestPDF:
    def test_report_filename(self, published_study):
        assert report_filename(published_study) == "10000001.pdf"

    def test_pdf_starts_with_signature(self, published_study):
        pdf = build_report_pdf(published_study)
        assert pdf.startswith(b"%PDF")

    def test_pdf_has_pages(self, published_study):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(build_report_pdf(published_study)))
        assert len(reader.pages) >= 1

    def test_pdf_title_contains_cedula(self, published_study):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(build_report_pdf(published_study)))
        assert published_study.patient.cedula in reader.metadata.title

    def test_pdf_text_contains_patient_and_disclaimer(self, published_study):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(build_report_pdf(published_study)))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert published_study.patient.cedula in text
        assert "Informe clínico" in text
        assert "No constituye diagnóstico médico definitivo" in text

    def test_pdf_contains_professional_text(self, published_study):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(build_report_pdf(published_study)))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "Opacidad focal" in text
        assert "Control con radiografía" in text

    def test_pdf_mentions_demo_mode(self, published_study):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(build_report_pdf(published_study)))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "demostración" in text.lower()

    def test_pdf_without_heatmap(self, published_study):
        published_study.heatmap_image.delete(save=False)
        published_study.save(update_fields=["heatmap_image"])
        pdf = build_report_pdf(published_study)
        assert pdf.startswith(b"%PDF")


class TestReportServices:
    def test_generate_requires_published(self, study, doctor):
        with pytest.raises(services.ReportError, match="Publica"):
            services.generate_report(study, user=doctor)

    def test_generate_creates_version_one(self, published_study, doctor):
        report = services.generate_report(published_study, user=doctor)
        assert report.version == 1
        assert len(report.sha256) == 64
        assert report.pdf_file
        assert published_study.events.filter(kind=StudyEvent.Kind.GENERATED).exists()

    def test_generate_increments_version(self, clinical_report, doctor):
        report = services.generate_report(clinical_report.study, user=doctor)
        assert report.version == 2

    def test_reprint_logs_reprinted_event(self, clinical_report, doctor):
        services.generate_report(clinical_report.study, user=doctor, reprint=True)
        assert clinical_report.study.events.filter(kind=StudyEvent.Kind.REPRINTED).exists()

    def test_can_email_false_without_address(self, clinical_report):
        clinical_report.study.patient.email = ""
        clinical_report.study.patient.save()
        allowed, reason = services.can_email(clinical_report)
        assert allowed is False
        assert "correo" in reason.lower()

    def test_can_email_false_without_consent(self, clinical_report):
        clinical_report.study.patient.consent_email = False
        clinical_report.study.patient.save()
        allowed, reason = services.can_email(clinical_report)
        assert allowed is False
        assert "autorizó" in reason

    def test_can_email_true(self, clinical_report):
        allowed, reason = services.can_email(clinical_report)
        assert allowed is True
        assert reason == ""

    def test_send_email_delivers_attachment(self, clinical_report, doctor):
        delivery = services.send_report_email(clinical_report, user=doctor)
        assert delivery.status == EmailDelivery.Status.SENT
        assert len(mail.outbox) == 1
        message = mail.outbox[0]
        assert message.to == ["laura@example.com"]
        assert message.attachments[0][0] == "10000001.pdf"
        assert message.attachments[0][2] == "application/pdf"

    def test_send_email_logs_event(self, clinical_report, doctor):
        services.send_report_email(clinical_report, user=doctor)
        assert clinical_report.study.events.filter(kind=StudyEvent.Kind.EMAILED).exists()

    def test_send_email_blocked_without_consent(self, clinical_report, doctor):
        clinical_report.study.patient.consent_email = False
        clinical_report.study.patient.save()
        with pytest.raises(services.EmailNotAllowed):
            services.send_report_email(clinical_report, user=doctor)
        assert EmailDelivery.objects.count() == 0

    def test_send_email_failure_is_recorded(self, clinical_report, doctor, monkeypatch):
        def explode(self, fail_silently=False):
            raise ConnectionError("SMTP no disponible")

        monkeypatch.setattr("django.core.mail.EmailMessage.send", explode)
        with pytest.raises(services.ReportError):
            services.send_report_email(clinical_report, user=doctor)
        delivery = EmailDelivery.objects.get()
        assert delivery.status == EmailDelivery.Status.FAILED
        assert "SMTP" in delivery.error

    def test_send_email_updates_report_timestamp(self, clinical_report, doctor):
        services.send_report_email(clinical_report, user=doctor)
        clinical_report.refresh_from_db()
        assert clinical_report.emailed_at is not None

    def test_console_backend_marks_simulated(self, clinical_report, doctor, settings):
        settings.EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

        delivery = services.send_report_email(clinical_report, user=doctor)

        assert delivery.status == EmailDelivery.Status.SIMULATED
        clinical_report.refresh_from_db()
        assert clinical_report.emailed_at is None
        event = clinical_report.study.events.filter(kind=StudyEvent.Kind.EMAILED).first()
        assert event is not None
        assert event.detail["status"] == "simulated"


class TestEmailForm:
    def test_form_prefills_recipient(self, clinical_report):
        form = EmailReportForm(report=clinical_report)
        assert form.fields["recipient"].initial == "laura@example.com"

    def test_form_requires_confirmation(self, clinical_report):
        form = EmailReportForm(data={"recipient": "laura@example.com"}, report=clinical_report)
        assert not form.is_valid()

    def test_form_rejects_without_consent(self, clinical_report):
        clinical_report.study.patient.consent_email = False
        clinical_report.study.patient.save()
        form = EmailReportForm(data={"confirm": "on"}, report=clinical_report)
        assert not form.is_valid()


class TestReportViews:
    def test_list_requires_doctor(self, patient_client):
        response = patient_client.get(reverse("reports:list"))
        assert response.status_code == 403

    def test_list_shows_reports(self, doctor_client, clinical_report):
        response = doctor_client.get(reverse("reports:list"))
        assert response.status_code == 200
        assert "10000001" in response.content.decode()

    def test_list_search(self, doctor_client, clinical_report):
        response = doctor_client.get(reverse("reports:list"), {"q": "Laura"})
        assert response.status_code == 200
        assert clinical_report.study.patient.full_name in response.content.decode()

    def test_generate_requires_post(self, doctor_client, published_study):
        response = doctor_client.get(reverse("reports:generate", args=[published_study.pk]))
        assert response.status_code == 405

    def test_generate_creates_report(self, doctor_client, published_study):
        response = doctor_client.post(reverse("reports:generate", args=[published_study.pk]))
        assert response.status_code == 302
        assert published_study.reports.count() == 1

    def test_generate_reprint_creates_version_two(self, doctor_client, clinical_report):
        response = doctor_client.post(
            reverse("reports:generate", args=[clinical_report.study_id]),
            {"reprint": "on"},
        )
        assert response.status_code == 302
        assert clinical_report.study.reports.count() == 2

    def test_download_pdf(self, doctor_client, clinical_report):
        response = doctor_client.get(
            reverse("reports:download", args=[clinical_report.study_id, clinical_report.version])
        )
        assert response.status_code == 200
        assert response["Content-Type"] == "application/pdf"
        assert "10000001.pdf" in response["Content-Disposition"]

    def test_download_logs_event(self, doctor_client, clinical_report):
        doctor_client.get(
            reverse("reports:download", args=[clinical_report.study_id, clinical_report.version])
        )
        assert clinical_report.study.events.filter(kind=StudyEvent.Kind.DOWNLOADED).exists()

    def test_download_old_version_logs_reprint(self, doctor_client, clinical_report, doctor):
        second = services.generate_report(clinical_report.study, user=doctor)
        doctor_client.get(
            reverse("reports:download", args=[clinical_report.study_id, clinical_report.version])
        )
        assert clinical_report.study.events.filter(kind=StudyEvent.Kind.REPRINTED).exists()
        assert second.version == 2

    def test_patient_can_download_own_published(self, patient_client, clinical_report):
        response = patient_client.get(
            reverse("reports:download", args=[clinical_report.study_id, clinical_report.version])
        )
        assert response.status_code == 200

    def test_other_patient_cannot_download(self, client, clinical_report, other_patient):
        from src.accounts.models import User

        other_user = User.objects.create_user(
            username=other_patient.cedula,
            email=other_patient.email,
            password="ClaveSegura2026*",
            role=User.Role.PATIENT,
            cedula=other_patient.cedula,
        )
        client.force_login(other_user)
        response = client.get(
            reverse("reports:download", args=[clinical_report.study_id, clinical_report.version])
        )
        assert response.status_code == 403

    def test_email_page_renders(self, doctor_client, clinical_report):
        response = doctor_client.get(
            reverse("reports:email", args=[clinical_report.study_id, clinical_report.version])
        )
        assert response.status_code == 200
        assert "laura@example.com" in response.content.decode()

    def test_email_page_warns_when_console(self, doctor_client, clinical_report, settings):
        settings.EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
        response = doctor_client.get(
            reverse("reports:email", args=[clinical_report.study_id, clinical_report.version])
        )
        assert response.status_code == 200
        assert "el correo no se envía" in response.content.decode()

    def test_email_post_console_shows_simulated_warning(
        self, doctor_client, clinical_report, settings
    ):
        settings.EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
        response = doctor_client.post(
            reverse("reports:email", args=[clinical_report.study_id, clinical_report.version]),
            {"confirm": "on"},
            follow=True,
        )
        assert response.status_code == 200
        assert "Correo simulado" in response.content.decode()
        delivery = clinical_report.deliveries.get()
        assert delivery.status == "simulated"

    def test_email_post_sends_and_redirects(self, doctor_client, clinical_report):
        response = doctor_client.post(
            reverse("reports:email", args=[clinical_report.study_id, clinical_report.version]),
            {"confirm": "on"},
        )
        assert response.status_code == 302
        assert len(mail.outbox) == 1

    def test_email_post_without_consent_shows_error(self, doctor_client, clinical_report):
        clinical_report.study.patient.consent_email = False
        clinical_report.study.patient.save()
        response = doctor_client.post(
            reverse("reports:email", args=[clinical_report.study_id, clinical_report.version]),
            {"confirm": "on"},
        )
        assert response.status_code == 200
        assert len(mail.outbox) == 0

    def test_email_requires_doctor(self, patient_client, clinical_report):
        response = patient_client.get(
            reverse("reports:email", args=[clinical_report.study_id, clinical_report.version])
        )
        assert response.status_code == 403
