from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.urls import reverse

from src.accounts.backends import EmailOrUsernameBackend
from src.accounts.forms import LoginForm, PortalAccessForm, ProfileForm
from src.accounts.models import User, cedula_validator

pytestmark = pytest.mark.django_db


class TestUserModel:
    def test_default_role_is_doctor(self):
        user = User(username="nuevo", email="nuevo@example.com")
        assert user.role == User.Role.DOCTOR

    def test_display_name_prefers_full_name(self, doctor):
        assert doctor.display_name == "Ana Pardo"

    def test_display_name_falls_back_to_username(self):
        user = User(username="sin-nombre", email="x@example.com")
        assert user.display_name == "sin-nombre"

    def test_str_includes_role(self, doctor):
        assert "Profesional de salud" in str(doctor)

    def test_is_doctor_true_for_doctor(self, doctor):
        assert doctor.is_doctor is True

    def test_is_doctor_true_for_superuser(self, admin_user):
        assert admin_user.is_doctor is True

    def test_is_doctor_false_for_patient(self, portal_user):
        assert portal_user.is_doctor is False

    def test_is_patient_true(self, portal_user):
        assert portal_user.is_patient is True

    def test_is_patient_false_for_doctor(self, doctor):
        assert doctor.is_patient is False

    @pytest.mark.parametrize("cedula", ["12345", "10000001", "123456789012345"])
    def test_valid_cedulas(self, cedula):
        assert cedula_validator(cedula) is None

    @pytest.mark.parametrize("cedula", ["1234", "1234567890123456", "12.345.678", "abc123"])
    def test_invalid_cedulas(self, cedula):
        with pytest.raises(ValidationError):
            cedula_validator(cedula)

    def test_email_is_unique(self, doctor):
        with pytest.raises(IntegrityError):
            User.objects.create_user(
                username="otro",
                email=doctor.email,
                password="ClaveSegura2026*",
            )

    def test_ordering_by_last_name(self, doctor, other_doctor):
        users = list(User.objects.filter(pk__in=[doctor.pk, other_doctor.pk]))
        assert users[0].last_name == "Pardo"


class TestAuthBackend:
    def test_authenticate_with_username(self, doctor):
        backend = EmailOrUsernameBackend()
        assert (
            backend.authenticate(None, username="medico@uao.edu.co", password="ClaveSegura2026*")
            == doctor
        )

    def test_authenticate_with_email_case_insensitive(self, doctor):
        backend = EmailOrUsernameBackend()
        assert (
            backend.authenticate(None, username="MEDICO@UAO.EDU.CO", password="ClaveSegura2026*")
            == doctor
        )

    def test_authenticate_wrong_password(self, doctor):
        backend = EmailOrUsernameBackend()
        assert backend.authenticate(None, username=doctor.email, password="incorrecta") is None

    def test_authenticate_unknown_user(self):
        backend = EmailOrUsernameBackend()
        assert backend.authenticate(None, username="nadie@example.com", password="x") is None

    def test_authenticate_inactive_user(self, doctor):
        doctor.is_active = False
        doctor.save()
        backend = EmailOrUsernameBackend()
        assert (
            backend.authenticate(None, username=doctor.email, password="ClaveSegura2026*") is None
        )

    def test_authenticate_without_credentials(self):
        backend = EmailOrUsernameBackend()
        assert backend.authenticate(None) is None


class TestAccountForms:
    def test_login_form_valid(self, doctor):
        form = LoginForm(data={"username": doctor.email, "password": "ClaveSegura2026*"})
        assert form.is_valid(), form.errors
        assert form.get_user() == doctor

    def test_login_form_invalid_message(self, doctor):
        form = LoginForm(data={"username": doctor.email, "password": "mala"})
        assert not form.is_valid()
        assert "incorrectos" in form.non_field_errors()[0]

    def test_profile_form_updates_fields(self, doctor):
        form = ProfileForm(
            data={
                "first_name": "Ana María",
                "last_name": "Pardo",
                "email": doctor.email,
                "profession": "Radiología pediátrica",
                "license_number": "MED-002",
            },
            instance=doctor,
        )
        assert form.is_valid(), form.errors
        user = form.save()
        assert user.first_name == "Ana María"
        assert user.profession == "Radiología pediátrica"

    def test_portal_access_form_initial_values(self, patient):
        form = PortalAccessForm(patient=patient)
        assert form.fields["username"].initial == patient.cedula
        assert form.fields["email"].initial == patient.email

    def test_portal_access_form_creates_patient_role(self, patient):
        form = PortalAccessForm(
            data={
                "username": patient.cedula,
                "email": patient.email,
                "first_name": patient.first_name,
                "last_name": patient.last_name,
                "password1": "ClaveMuySegura2026*",
                "password2": "ClaveMuySegura2026*",
            },
            patient=patient,
        )
        assert form.is_valid(), form.errors
        user = form.save()
        assert user.role == User.Role.PATIENT
        assert user.cedula == patient.cedula

    def test_portal_access_form_rejects_mismatched_passwords(self, patient):
        form = PortalAccessForm(
            data={
                "username": patient.cedula,
                "email": patient.email,
                "first_name": patient.first_name,
                "last_name": patient.last_name,
                "password1": "ClaveMuySegura2026*",
                "password2": "OtraClave2026*",
            },
            patient=patient,
        )
        assert not form.is_valid()


class TestLogoutAccess:
    def test_doctor_dashboard_has_logout_in_topbar(self, doctor_client):
        response = doctor_client.get(reverse("core:dashboard"))
        content = response.content.decode()
        assert "Salir" in content
        assert f'action="{reverse("accounts:logout")}"' in content

    def test_patient_portal_has_logout_in_topbar(self, patient_client):
        response = patient_client.get(reverse("patients:portal_history"))
        content = response.content.decode()
        assert "Salir" in content
        assert f'action="{reverse("accounts:logout")}"' in content


class TestAccountViews:
    def test_login_page_renders(self, client):
        response = client.get(reverse("accounts:login"))
        assert response.status_code == 200
        assert "Entrar" in response.content.decode()

    def test_login_redirects_to_dashboard(self, client, doctor):
        response = client.post(
            reverse("accounts:login"),
            {"username": doctor.email, "password": "ClaveSegura2026*"},
        )
        assert response.status_code == 302
        assert response.url == reverse("core:dashboard")

    def test_authenticated_user_redirected_away_from_login(self, doctor_client):
        response = doctor_client.get(reverse("accounts:login"))
        assert response.status_code == 302

    def test_logout_requires_post(self, doctor_client):
        response = doctor_client.get(reverse("accounts:logout"))
        assert response.status_code == 405

    def test_logout_post_clears_session(self, doctor_client):
        response = doctor_client.post(reverse("accounts:logout"))
        assert response.status_code == 302

    def test_profile_requires_login(self, client):
        response = client.get(reverse("accounts:profile"))
        assert response.status_code == 302

    def test_profile_update(self, doctor_client, doctor):
        response = doctor_client.post(
            reverse("accounts:profile"),
            {
                "first_name": "Ana",
                "last_name": "Pardo Velasco",
                "email": doctor.email,
                "profession": "Radiología",
                "license_number": "MED-001",
            },
        )
        assert response.status_code == 302
        doctor.refresh_from_db()
        assert doctor.last_name == "Pardo Velasco"

    def test_password_change_page(self, doctor_client):
        response = doctor_client.get(reverse("accounts:password_change"))
        assert response.status_code == 200

    def test_password_change_updates_credentials(self, doctor_client, doctor):
        response = doctor_client.post(
            reverse("accounts:password_change"),
            {
                "old_password": "ClaveSegura2026*",
                "new_password1": "NuevaClave2026*",
                "new_password2": "NuevaClave2026*",
            },
        )
        assert response.status_code == 302
        doctor.refresh_from_db()
        assert doctor.check_password("NuevaClave2026*")
