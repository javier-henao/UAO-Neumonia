from __future__ import annotations

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from src.accounts.models import User
from src.studies import services
from src.studies.forms import PublishStudyForm, StudyUploadForm
from src.studies.models import Study, StudyEvent, heatmap_upload_path, study_upload_path

pytestmark = pytest.mark.django_db


class TestStudyModel:
    def test_uuid_primary_key(self, study):
        assert study.pk is not None
        assert len(str(study.pk)) == 36

    def test_default_status_draft_for_new_instance(self, patient, doctor):
        study = Study(patient=patient, created_by=doctor)
        assert study.status == Study.Status.DRAFT

    def test_str_includes_patient(self, study):
        assert study.patient.full_name in str(study)

    def test_get_absolute_url(self, study):
        assert study.get_absolute_url() == reverse("studies:detail", args=[study.pk])

    def test_probability_percent_none(self, study):
        study.probability = None
        assert study.probability_percent == "—"

    def test_probability_percent_formats(self, study):
        study.probability = 0.8734
        assert study.probability_percent == "87.3%"

    def test_heatmap_available(self, study):
        assert study.heatmap_available is True

    def test_is_demo(self, study):
        assert study.is_demo is True

    def test_report_title_contains_cedula(self, study):
        assert study.patient.cedula in study.report_title

    def test_can_be_viewed_by_anonymous(self, study):
        assert study.can_be_viewed_by(AnonymousUser()) is False

    def test_can_be_viewed_by_doctor(self, study, doctor):
        assert study.can_be_viewed_by(doctor) is True

    def test_patient_can_view_own_published(self, published_study, portal_user):
        assert published_study.can_be_viewed_by(portal_user) is True

    def test_patient_cannot_view_own_draft(self, study, portal_user):
        assert study.can_be_viewed_by(portal_user) is False

    def test_patient_cannot_view_other_patient(self, published_study, other_patient, doctor):
        other_user = User.objects.create_user(
            username=other_patient.cedula,
            email=other_patient.email,
            password="ClaveSegura2026*",
            role=User.Role.PATIENT,
            cedula=other_patient.cedula,
        )
        other_patient.user = other_user
        other_patient.save()
        assert published_study.can_be_viewed_by(other_user) is False

    def test_upload_paths_are_private(self, study):
        assert "studies/10000001" in study_upload_path(study, "x.png")
        assert "studies/10000001" in heatmap_upload_path(study, "x.jpg")
        assert heatmap_upload_path(study, "x.txt").endswith(".png")


class TestStudyEvent:
    def test_actor_label_without_actor(self, study):
        event = StudyEvent.objects.create(study=study, kind=StudyEvent.Kind.CREATED)
        assert event.actor_label == "Sistema"

    def test_actor_label_doctor(self, study, doctor):
        event = StudyEvent.objects.create(study=study, kind=StudyEvent.Kind.VIEWED, actor=doctor)
        assert event.actor_label == "Ana Pardo"

    def test_actor_label_portal_patient(self, published_study, portal_user):
        event = StudyEvent.objects.create(
            study=published_study,
            kind=StudyEvent.Kind.DOWNLOADED,
            actor=portal_user,
        )
        assert event.actor_label == "Portal del paciente"

    def test_ordering_most_recent_first(self, study):
        first = StudyEvent.objects.create(study=study, kind=StudyEvent.Kind.CREATED)
        second = StudyEvent.objects.create(study=study, kind=StudyEvent.Kind.VIEWED)
        events = list(study.events.all())
        assert events[0] == second
        assert events[1] == first


class TestUploadValidation:
    def test_valid_png(self, uploaded_image):
        assert services.validate_upload(uploaded_image) == ".png"

    def test_invalid_extension(self):
        upload = SimpleUploadedFile("documento.txt", b"texto", content_type="text/plain")
        with pytest.raises(services.InvalidUpload, match="Formato"):
            services.validate_upload(upload)

    def test_missing_file(self):
        with pytest.raises(services.InvalidUpload):
            services.validate_upload(None)

    def test_empty_file(self):
        upload = SimpleUploadedFile("vacio.png", b"", content_type="image/png")
        with pytest.raises(services.InvalidUpload, match="vacío"):
            services.validate_upload(upload)

    def test_size_limit(self, settings):
        settings.ML_MAX_UPLOAD_BYTES = 10
        upload = SimpleUploadedFile("grande.png", b"x" * 50, content_type="image/png")
        with pytest.raises(services.InvalidUpload, match="límite"):
            services.validate_upload(upload)


class TestStudyServices:
    def test_create_study_processes_and_logs(self, study):
        assert study.status == Study.Status.PROCESSED
        assert study.prediction in dict(Study.Prediction.choices)
        assert study.image_sha256
        assert study.heatmap_image
        kinds = set(study.events.values_list("kind", flat=True))
        assert StudyEvent.Kind.CREATED in kinds
        assert StudyEvent.Kind.PROCESSED in kinds

    def test_create_study_sets_predictor_mode(self, study):
        assert study.predictor_mode == "demo"
        assert study.model_version.startswith("demo-")

    def test_create_study_without_model_keeps_draft(
        self, patient, doctor, uploaded_image, settings, tmp_path
    ):
        settings.ML_DEMO_MODE = False
        settings.ML_MODEL_PATH = tmp_path / "no-existe.h5"
        study = services.create_study(patient=patient, user=doctor, uploaded_file=uploaded_image)
        assert study.status == Study.Status.DRAFT
        assert study.prediction == ""
        assert "modelo" in study.notes.lower()
        assert study.events.filter(kind=StudyEvent.Kind.CREATED).exists()

    def test_create_study_handles_preprocess_error(
        self, patient, doctor, uploaded_image, monkeypatch
    ):
        from src.ml.preprocess_img import PreprocessError

        def explode(_array):
            raise PreprocessError("La imagen contiene NaN o infinitos")

        monkeypatch.setattr("src.studies.services.analyze", explode)
        study = services.create_study(patient=patient, user=doctor, uploaded_file=uploaded_image)
        assert study.status == Study.Status.DRAFT
        assert study.prediction == ""
        assert "NaN" in study.notes

    def test_process_published_study_raises(self, published_study, doctor):
        with pytest.raises(services.StudyAlreadyPublished):
            services.process_study(published_study, doctor)

    def test_publish_requires_impression(self, study):
        with pytest.raises(services.StudyError, match="impresión"):
            services.publish_study(
                study, user=study.created_by, professional_impression=" ", recommendations="Algo"
            )

    def test_publish_requires_recommendations(self, study):
        with pytest.raises(services.StudyError, match="recomendaciones"):
            services.publish_study(
                study,
                user=study.created_by,
                professional_impression="Impresión válida",
                recommendations=" ",
            )

    def test_publish_sets_fields_and_event(self, study, doctor):
        published = services.publish_study(
            study,
            user=doctor,
            professional_impression="Impresión diagnóstica de prueba.",
            recommendations="Recomendaciones de prueba.",
        )
        assert published.status == Study.Status.PUBLISHED
        assert published.published_at is not None
        assert published.published_by == doctor
        assert published.events.filter(kind=StudyEvent.Kind.PUBLISHED).exists()

    def test_record_event_uses_forwarded_ip(self, study, doctor, rf):
        request = rf.get("/", HTTP_X_FORWARDED_FOR="203.0.113.9, 10.0.0.1")
        event = services.record_event(study, StudyEvent.Kind.VIEWED, actor=doctor, request=request)
        assert event.ip_address == "203.0.113.9"

    def test_record_event_handles_missing_ip(self, study, rf):
        request = rf.get("/")
        request.META.pop("REMOTE_ADDR", None)
        event = services.record_event(study, StudyEvent.Kind.VIEWED, request=request)
        assert event.ip_address is None


class TestStudyForms:
    def test_upload_form_valid(self, uploaded_image):
        form = StudyUploadForm(data={}, files={"image": uploaded_image})
        assert form.is_valid(), form.errors

    def test_upload_form_rejects_extension(self):
        upload = SimpleUploadedFile("x.pdf", b"%PDF", content_type="application/pdf")
        form = StudyUploadForm(data={}, files={"image": upload})
        assert not form.is_valid()
        assert "image" in form.errors

    def test_publish_form_rejects_short_impression(self, study):
        form = PublishStudyForm(
            data={"professional_impression": "corto", "recommendations": "Recomendación válida."},
            instance=study,
        )
        assert not form.is_valid()
        assert "professional_impression" in form.errors

    def test_publish_form_rejects_short_recommendations(self, study):
        form = PublishStudyForm(
            data={
                "professional_impression": "Impresión diagnóstica suficientemente larga.",
                "recommendations": "corto",
            },
            instance=study,
        )
        assert not form.is_valid()
        assert "recommendations" in form.errors

    def test_publish_form_valid(self, study):
        form = PublishStudyForm(
            data={
                "professional_impression": "Impresión diagnóstica suficientemente larga.",
                "recommendations": "Recomendaciones suficientemente largas.",
            },
            instance=study,
        )
        assert form.is_valid(), form.errors


class TestStudyViews:
    def test_create_without_patient_shows_search(self, doctor_client):
        response = doctor_client.get(reverse("studies:create"))
        assert response.status_code == 200
        assert "Paso 1" in response.content.decode()

    def test_create_with_patient_shows_form(self, doctor_client, patient):
        response = doctor_client.get(reverse("studies:create"), {"cedula": patient.cedula})
        assert response.status_code == 200
        assert patient.full_name in response.content.decode()

    def test_create_unknown_cedula_shows_error(self, doctor_client):
        response = doctor_client.get(reverse("studies:create"), {"cedula": "99999999"})
        assert response.status_code == 200
        assert "No encontramos" in response.content.decode()

    def test_create_post_creates_study(self, doctor_client, patient, uploaded_image):
        response = doctor_client.post(
            reverse("studies:create"),
            {"cedula": patient.cedula, "image": uploaded_image},
        )
        assert response.status_code == 302
        study = Study.objects.get(patient=patient)
        assert study.prediction

    def test_create_post_without_patient_errors(self, doctor_client, uploaded_image):
        response = doctor_client.post(
            reverse("studies:create"),
            {"cedula": "", "image": uploaded_image},
        )
        assert response.status_code == 200
        assert "Selecciona un paciente" in response.content.decode()

    def test_detail_logs_viewed_event(self, doctor_client, study):
        response = doctor_client.get(reverse("studies:detail", args=[study.pk]))
        assert response.status_code == 200
        assert study.events.filter(kind=StudyEvent.Kind.VIEWED).exists()

    def test_patient_can_view_own_published(self, patient_client, published_study):
        response = patient_client.get(reverse("studies:detail", args=[published_study.pk]))
        assert response.status_code == 200

    def test_patient_cannot_view_own_draft(self, patient_client, study):
        response = patient_client.get(reverse("studies:detail", args=[study.pk]))
        assert response.status_code == 403

    def test_access_denied_is_logged(self, patient_client, study):
        patient_client.get(reverse("studies:detail", args=[study.pk]))
        assert study.events.filter(kind=StudyEvent.Kind.ACCESS_DENIED).exists()

    def test_publish_view_updates_study(self, doctor_client, study):
        response = doctor_client.post(
            reverse("studies:publish", args=[study.pk]),
            {
                "professional_impression": "Impresión diagnóstica de prueba con detalle.",
                "recommendations": "Recomendaciones de prueba con detalle.",
            },
        )
        assert response.status_code == 302
        study.refresh_from_db()
        assert study.status == Study.Status.PUBLISHED

    def test_publish_get_redirects(self, doctor_client, study):
        response = doctor_client.get(reverse("studies:publish", args=[study.pk]))
        assert response.status_code == 302

    def test_publish_invalid_shows_error(self, doctor_client, study):
        response = doctor_client.post(
            reverse("studies:publish", args=[study.pk]),
            {"professional_impression": "corto", "recommendations": "corto"},
        )
        assert response.status_code == 302
        study.refresh_from_db()
        assert study.status == Study.Status.PROCESSED

    def test_original_image_available_to_doctor(self, doctor_client, study):
        response = doctor_client.get(reverse("studies:original_image", args=[study.pk]))
        assert response.status_code == 200
        assert response["Content-Type"] in {"application/octet-stream", "image/png"}

    def test_heatmap_available_to_doctor(self, doctor_client, study):
        response = doctor_client.get(reverse("studies:heatmap_image", args=[study.pk]))
        assert response.status_code == 200
        assert response["Content-Type"] == "image/png"

    def test_image_requires_authentication(self, client, study):
        response = client.get(reverse("studies:original_image", args=[study.pk]))
        assert response.status_code == 302

    def test_image_denied_to_other_patient(self, patient_client, study):
        response = patient_client.get(reverse("studies:heatmap_image", args=[study.pk]))
        assert response.status_code == 403
