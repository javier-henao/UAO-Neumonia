from __future__ import annotations

import json

import pytest
from django.contrib.auth.models import AnonymousUser
from django.urls import reverse

from src.core import views
from src.core.context_processors import product_context
from src.core.middleware import RequestAuditMiddleware

pytestmark = pytest.mark.django_db


class TestPublicPages:
    def test_landing_anonymous(self, client):
        response = client.get(reverse("core:landing"))
        assert response.status_code == 200
        assert "Una segunda lectura" in response.content.decode()

    def test_landing_authenticated_redirects(self, doctor_client):
        response = doctor_client.get(reverse("core:landing"))
        assert response.status_code == 302
        assert response.url == reverse("core:dashboard")

    def test_about(self, client):
        response = client.get(reverse("core:about"))
        assert response.status_code == 200
        assert "CRISP-DM" in response.content.decode()

    def test_patients_info(self, client):
        response = client.get(reverse("core:patients_info"))
        assert response.status_code == 200
        assert "Para pacientes" in response.content.decode()

    def test_patients_info_shows_contact_email(self, client):
        response = client.get(reverse("core:patients_info"))
        content = response.content.decode()
        assert "Cómo obtener acceso" in content
        assert "contacto@javierhenao.com" in content

    def test_privacy(self, client):
        response = client.get(reverse("core:privacy"))
        assert response.status_code == 200
        assert "Ley 1581" in response.content.decode()

    def test_health_endpoint(self, client):
        response = client.get(reverse("core:health"))
        assert response.status_code == 200
        payload = json.loads(response.content)
        assert payload["database"] == "ok"
        assert payload["status"] == "ok"
        assert payload["demo_mode"] is True
        assert payload["model_available"] is False

    def test_base_template_has_color_scheme(self, client):
        response = client.get(reverse("core:landing"))
        content = response.content.decode()
        assert 'name="color-scheme"' in content
        assert 'name="theme"' in content
        assert "Saltar al contenido" in content

    def test_security_headers(self, client):
        response = client.get(reverse("core:landing"))
        assert response["X-Content-Type-Options"] == "nosniff"
        assert response["X-Frame-Options"] == "DENY"
        assert response["Referrer-Policy"] == "same-origin"

    def test_html_is_not_cached(self, client):
        response = client.get(reverse("core:patients_info"))
        assert "no-store" in response["Cache-Control"]


class TestDashboard:
    def test_requires_login(self, client):
        response = client.get(reverse("core:dashboard"))
        assert response.status_code == 302
        assert reverse("accounts:login") in response.url

    def test_patient_redirected_to_history(self, patient_client):
        response = patient_client.get(reverse("core:dashboard"))
        assert response.status_code == 302
        assert response.url == reverse("patients:portal_history")

    def test_doctor_sees_counts(self, doctor_client, study):
        response = doctor_client.get(reverse("core:dashboard"))
        assert response.status_code == 200
        assert response.context["patient_count"] == 1
        assert response.context["study_count"] == 1

    def test_demo_banner(self, doctor_client):
        response = doctor_client.get(reverse("core:dashboard"))
        assert "Modo demostración activo" in response.content.decode()


class TestErrorViews:
    def test_403_view(self, rf):
        response = views.error_403(rf.get("/"))
        assert response.status_code == 403

    def test_404_view(self, rf):
        response = views.error_404(rf.get("/"))
        assert response.status_code == 404

    def test_500_view(self, rf):
        response = views.error_500(rf.get("/"))
        assert response.status_code == 500


class TestMiddleware:
    def test_adds_correlation_id(self, rf):
        middleware = RequestAuditMiddleware(lambda request: _response())
        request = rf.get("/")
        response = middleware(request)
        assert response["X-Request-ID"] == request.correlation_id

    def test_keeps_incoming_request_id(self, rf):
        middleware = RequestAuditMiddleware(lambda request: _response())
        response = middleware(rf.get("/", HTTP_X_REQUEST_ID="abc123"))
        assert response["X-Request-ID"] == "abc123"

    def test_permissions_policy(self, rf):
        middleware = RequestAuditMiddleware(lambda request: _response())
        response = middleware(rf.get("/"))
        assert "camera=()" in response["Permissions-Policy"]


class TestContextProcessor:
    def test_product_context(self, rf):
        context = product_context(rf.get("/"))
        assert context["product_name"] == "UAO Neumonía"
        assert "demo_mode" in context

    def test_context_processor_registered(self, client):
        response = client.get(reverse("core:landing"))
        assert response.context["institution"] == "Universidad Autónoma de Occidente"


class TestAnonymousAccess:
    def test_anonymous_user_flags(self):
        user = AnonymousUser()
        assert user.is_authenticated is False

    def test_anonymous_cannot_view_study(self, study):
        assert study.can_be_viewed_by(AnonymousUser()) is False


def _response():
    from django.http import HttpResponse

    return HttpResponse("ok")
