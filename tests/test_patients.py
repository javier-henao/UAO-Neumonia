from __future__ import annotations

import datetime as dt

import pytest
from django.db import IntegrityError
from django.urls import reverse
from django.utils import timezone

from src.patients.forms import PatientForm
from src.patients.models import Patient
from src.studies.services import create_study, publish_study

pytestmark = pytest.mark.django_db


def patient_payload(**overrides):
    payload = {
        "first_name": "Laura",
        "last_name": "Gómez",
        "cedula": "30000003",
        "birth_date": "1990-05-10",
        "sex": "F",
        "email": "laura.gomez@example.com",
        "phone": "3000000000",
        "consent_data": "on",
        "consent_email": "on",
        "notes": "",
    }
    payload.update(overrides)
    return payload


class TestPatientModel:
    def test_full_name(self, patient):
        assert patient.full_name == "Laura Gómez"

    def test_age_with_birthday_passed(self, doctor):
        patient = Patient.objects.create(
            cedula="40000004",
            first_name="Ana",
            last_name="Díaz",
            birth_date=dt.date(2000, 1, 1),
            created_by=doctor,
            consent_data=True,
        )
        today = timezone.localdate()
        expected = today.year - 2000 - ((today.month, today.day) < (1, 1))
        assert patient.age == expected

    def test_age_none_without_birth_date(self, patient):
        patient.birth_date = None
        assert patient.age is None
        assert patient.age_display == "Sin fecha de nacimiento"

    def test_age_display(self, patient):
        assert "años" in patient.age_display

    def test_str_includes_cedula(self, patient):
        assert patient.cedula in str(patient)

    def test_get_absolute_url(self, patient):
        assert patient.get_absolute_url() == reverse("patients:detail", args=[patient.cedula])

    def test_save_normalizes_fields(self, doctor):
        patient = Patient.objects.create(
            cedula=" 50000005 ",
            first_name="  María ",
            last_name=" Pérez ",
            email="MARIA@EXAMPLE.COM",
            created_by=doctor,
            consent_data=True,
        )
        assert patient.cedula == "50000005"
        assert patient.first_name == "María"
        assert patient.last_name == "Pérez"
        assert patient.email == "maria@example.com"

    def test_cedula_is_unique(self, patient, doctor):
        with pytest.raises(IntegrityError):
            Patient.objects.create(
                cedula=patient.cedula,
                first_name="Otro",
                last_name="Paciente",
                created_by=doctor,
            )

    def test_ordering(self, patient, other_patient):
        assert list(Patient.objects.all()) == [patient, other_patient]

    def test_portal_relation(self, patient, portal_user):
        patient.refresh_from_db()
        assert patient.user == portal_user
        assert portal_user.patient_profile == patient


class TestPatientForm:
    def test_valid_form(self):
        form = PatientForm(data=patient_payload())
        assert form.is_valid(), form.errors

    def test_consent_required(self):
        form = PatientForm(data=patient_payload(consent_data=""))
        assert not form.is_valid()
        assert "consent_data" in form.errors

    def test_email_consent_requires_email(self):
        form = PatientForm(data=patient_payload(consent_email="on", email=""))
        assert not form.is_valid()
        assert "email" in form.errors

    def test_future_birth_date_rejected(self):
        future = (timezone.localdate() + dt.timedelta(days=1)).isoformat()
        form = PatientForm(data=patient_payload(birth_date=future))
        assert not form.is_valid()
        assert "birth_date" in form.errors

    def test_invalid_cedula_rejected(self):
        form = PatientForm(data=patient_payload(cedula="12.345"))
        assert not form.is_valid()
        assert "cedula" in form.errors

    def test_edit_form_instance(self, patient):
        form = PatientForm(instance=patient)
        assert form.initial["cedula"] == patient.cedula

    def test_notes_optional(self):
        form = PatientForm(data=patient_payload(notes=""))
        assert form.is_valid(), form.errors


class TestPatientViews:
    def test_list_requires_doctor(self, patient_client):
        response = patient_client.get(reverse("patients:list"))
        assert response.status_code == 403

    def test_list_requires_login(self, client):
        response = client.get(reverse("patients:list"))
        assert response.status_code == 302

    def test_list_shows_patients(self, doctor_client, patient):
        response = doctor_client.get(reverse("patients:list"))
        assert response.status_code == 200
        assert patient.full_name.encode() in response.content

    def test_list_searches_by_cedula(self, doctor_client, patient, other_patient):
        response = doctor_client.get(reverse("patients:list"), {"q": other_patient.cedula})
        content = response.content.decode()
        assert other_patient.full_name in content
        assert patient.full_name not in content

    def test_list_searches_by_name(self, doctor_client, patient):
        response = doctor_client.get(reverse("patients:list"), {"q": "Laura"})
        assert response.status_code == 200
        assert patient.full_name in response.content.decode()

    def test_list_without_results(self, doctor_client):
        response = doctor_client.get(reverse("patients:list"), {"q": "zzzz"})
        assert response.status_code == 200
        assert "No encontramos pacientes" in response.content.decode()

    def test_create_patient(self, doctor_client, doctor):
        response = doctor_client.post(reverse("patients:create"), patient_payload())
        assert response.status_code == 302
        created = Patient.objects.get(cedula="30000003")
        assert created.created_by == doctor

    def test_create_patient_invalid_shows_errors(self, doctor_client):
        response = doctor_client.post(reverse("patients:create"), patient_payload(consent_data=""))
        assert response.status_code == 200
        assert "consent_data" in response.context["form"].errors

    def test_detail_shows_studies(self, doctor_client, study):
        response = doctor_client.get(reverse("patients:detail", args=[study.patient.cedula]))
        assert response.status_code == 200
        assert study.patient.full_name in response.content.decode()

    def test_detail_404_for_unknown(self, doctor_client):
        response = doctor_client.get(reverse("patients:detail", args=["99999999"]))
        assert response.status_code == 404

    def test_edit_patient(self, doctor_client, patient):
        response = doctor_client.post(
            reverse("patients:edit", args=[patient.cedula]),
            patient_payload(cedula=patient.cedula, first_name="Laura Victoria"),
        )
        assert response.status_code == 302
        patient.refresh_from_db()
        assert patient.first_name == "Laura Victoria"

    def test_portal_access_creates_user(self, doctor_client, patient):
        response = doctor_client.post(
            reverse("patients:portal_access", args=[patient.cedula]),
            {
                "username": patient.cedula,
                "email": "nuevo@example.com",
                "first_name": patient.first_name,
                "last_name": patient.last_name,
                "password1": "ClaveMuySegura2026*",
                "password2": "ClaveMuySegura2026*",
            },
        )
        assert response.status_code == 302
        patient.refresh_from_db()
        assert patient.user is not None
        assert patient.user.email == "nuevo@example.com"

    def test_portal_access_is_idempotent(self, doctor_client, patient, portal_user):
        response = doctor_client.post(reverse("patients:portal_access", args=[patient.cedula]), {})
        assert response.status_code == 302
        patient.refresh_from_db()
        assert patient.user == portal_user

    def test_patient_cannot_view_other_patient(self, patient_client, other_patient):
        response = patient_client.get(reverse("patients:detail", args=[other_patient.cedula]))
        assert response.status_code == 403

    def test_portal_history_lists_only_published(
        self, patient_client, patient, doctor, uploaded_image
    ):
        draft = create_study(patient=patient, user=doctor, uploaded_file=uploaded_image)
        published = publish_study(
            draft,
            user=doctor,
            professional_impression="Impresión de prueba suficientemente larga para publicar.",
            recommendations="Recomendación de prueba suficientemente larga.",
        )
        response = patient_client.get(reverse("patients:portal_history"))
        assert response.status_code == 200
        studies = list(response.context["studies"])
        assert studies == [published]
        assert "Impresión de prueba" in response.content.decode()

    def test_portal_history_requires_patient(self, doctor_client):
        response = doctor_client.get(reverse("patients:portal_history"))
        assert response.status_code == 403

    def test_portal_profile_shows_own_data(self, patient_client, patient):
        response = patient_client.get(reverse("patients:portal_profile"))
        assert response.status_code == 200
        assert patient.cedula in response.content.decode()

    def test_portal_profile_shows_support_email(self, patient_client):
        response = patient_client.get(reverse("patients:portal_profile"))
        content = response.content.decode()
        assert "contacto@javierhenao.com" in content
        assert "japolanco" not in content

    def test_portal_profile_requires_login(self, client):
        response = client.get(reverse("patients:portal_profile"))
        assert response.status_code == 302

    def test_pagination_keeps_order(self, doctor_client, doctor):
        for index in range(25):
            Patient.objects.create(
                cedula=f"6000{index:04d}",
                first_name=f"Paciente {index}",
                last_name="Prueba",
                created_by=doctor,
                consent_data=True,
            )
        response = doctor_client.get(reverse("patients:list"))
        assert response.status_code == 200
        assert response.context["page_obj"].paginator.num_pages == 2
