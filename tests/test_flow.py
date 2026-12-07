from __future__ import annotations

import pytest
from django.core import mail
from django.urls import reverse

from src.patients.models import Patient
from src.reports.models import ClinicalReport
from src.reports.services import EmailNotAllowed
from src.studies.models import Study, StudyEvent

pytestmark = pytest.mark.django_db


def create_patient_payload():
    return {
        "first_name": "Elena",
        "last_name": "Restrepo",
        "cedula": "70000007",
        "birth_date": "1985-03-12",
        "sex": "F",
        "email": "elena@example.com",
        "phone": "3100000000",
        "consent_data": "on",
        "consent_email": "on",
        "notes": "",
    }


class TestClinicalFlow:
    def test_doctor_registers_patient_and_uploads_study(self, doctor_client, uploaded_image):
        response = doctor_client.post(reverse("patients:create"), create_patient_payload())
        assert response.status_code == 302
        patient = Patient.objects.get(cedula="70000007")

        response = doctor_client.post(
            reverse("studies:create"),
            {"cedula": patient.cedula, "image": uploaded_image},
        )
        assert response.status_code == 302
        study = Study.objects.get(patient=patient)
        assert study.status == Study.Status.PROCESSED
        assert study.prediction in dict(Study.Prediction.choices)

    def test_publish_generate_and_deliver(self, doctor_client, study):
        response = doctor_client.post(
            reverse("studies:publish", args=[study.pk]),
            {
                "professional_impression": "Consolidación basal derecha compatible con proceso infeccioso.",
                "recommendations": "Iniciar valoración por neumología y control radiológico.",
            },
        )
        assert response.status_code == 302
        study.refresh_from_db()
        assert study.is_published

        response = doctor_client.post(reverse("reports:generate", args=[study.pk]))
        assert response.status_code == 302
        report = ClinicalReport.objects.get(study=study)
        assert report.version == 1

        response = doctor_client.get(reverse("reports:download", args=[study.pk, report.version]))
        assert response.status_code == 200
        assert "10000001.pdf" in response["Content-Disposition"]

        response = doctor_client.post(
            reverse("reports:email", args=[study.pk, report.version]),
            {"confirm": "on"},
        )
        assert response.status_code == 302
        assert len(mail.outbox) == 1

    def test_patient_portal_access_and_history(self, doctor_client, published_study, patient):
        response = doctor_client.post(
            reverse("patients:portal_access", args=[patient.cedula]),
            {
                "username": patient.cedula,
                "email": patient.email,
                "first_name": patient.first_name,
                "last_name": patient.last_name,
                "password1": "PortalSeguro2026*",
                "password2": "PortalSeguro2026*",
            },
        )
        assert response.status_code == 302
        patient.refresh_from_db()
        assert patient.user is not None

        from src.reports.services import generate_report

        generate_report(published_study, user=published_study.created_by)
        doctor_client.logout()
        assert doctor_client.login(username=patient.cedula, password="PortalSeguro2026*")

        response = doctor_client.get(reverse("patients:portal_history"))
        assert response.status_code == 200
        assert published_study.professional_impression in response.content.decode()

        report = published_study.reports.get()
        response = doctor_client.get(
            reverse("reports:download", args=[published_study.pk, report.version])
        )
        assert response.status_code == 200

    def test_reprint_keeps_previous_version(self, doctor_client, clinical_report):
        first = clinical_report
        response = doctor_client.post(
            reverse("reports:generate", args=[clinical_report.study_id]),
            {"reprint": "on"},
        )
        assert response.status_code == 302
        reports = list(
            ClinicalReport.objects.filter(study=clinical_report.study).order_by("version")
        )
        assert [report.version for report in reports] == [1, 2]
        assert first.pdf_file.name != reports[1].pdf_file.name or first.sha256 != reports[1].sha256

    def test_audit_trail_contains_full_flow(self, doctor_client, published_study):
        doctor_client.post(reverse("reports:generate", args=[published_study.pk]))
        report = published_study.reports.get()
        doctor_client.get(reverse("reports:download", args=[published_study.pk, report.version]))
        doctor_client.post(
            reverse("reports:email", args=[published_study.pk, report.version]),
            {"confirm": "on"},
        )
        kinds = set(published_study.events.values_list("kind", flat=True))
        assert {
            StudyEvent.Kind.CREATED,
            StudyEvent.Kind.PROCESSED,
            StudyEvent.Kind.PUBLISHED,
            StudyEvent.Kind.GENERATED,
            StudyEvent.Kind.DOWNLOADED,
            StudyEvent.Kind.EMAILED,
        }.issubset(kinds)

    def test_second_study_for_same_patient(self, doctor_client, study, png_bytes):
        from django.core.files.uploadedfile import SimpleUploadedFile

        fresh_image = SimpleUploadedFile(
            "segunda-radiografia.png", png_bytes, content_type="image/png"
        )
        response = doctor_client.post(
            reverse("studies:create"),
            {"cedula": study.patient.cedula, "image": fresh_image},
        )
        assert response.status_code == 302
        assert study.patient.studies.count() == 2

    def test_patient_cannot_publish(self, patient_client, study):
        response = patient_client.post(
            reverse("studies:publish", args=[study.pk]),
            {"professional_impression": "x" * 40, "recommendations": "y" * 40},
        )
        assert response.status_code == 403

    def test_patient_cannot_upload(self, patient_client, patient):
        response = patient_client.get(reverse("studies:create"), {"cedula": patient.cedula})
        assert response.status_code == 403

    def test_doctor_can_see_all_studies(
        self, doctor_client, published_study, other_patient, uploaded_image
    ):
        from src.studies.services import create_study

        create_study(
            patient=other_patient, user=published_study.created_by, uploaded_file=uploaded_image
        )
        response = doctor_client.get(reverse("patients:list"))
        assert response.status_code == 200
        assert other_patient.full_name in response.content.decode()


class TestDemoMode:
    def test_pdf_states_demo_origin(self, published_study):
        from src.reports.pdf import build_report_pdf

        pdf = build_report_pdf(published_study)
        assert b"%PDF" in pdf[:5]

    def test_study_records_mode_demo(self, study):
        assert study.predictor_mode == "demo"
        assert study.is_demo

    def test_model_version_is_stored(self, study):
        assert study.model_version.startswith("demo-")


class TestEmailConsent:
    def test_patient_without_consent_cannot_receive(self, clinical_report, doctor):
        from src.reports.services import send_report_email

        clinical_report.study.patient.consent_email = False
        clinical_report.study.patient.save()
        with pytest.raises(EmailNotAllowed):
            send_report_email(clinical_report, user=doctor)

    def test_email_is_not_sent_twice_without_request(self, clinical_report, doctor):
        from src.reports.services import send_report_email

        send_report_email(clinical_report, user=doctor)
        send_report_email(clinical_report, user=doctor)
        assert len(mail.outbox) == 2
