from __future__ import annotations

import pytest
from django.core.management import call_command

from src.accounts.models import User
from src.patients.models import Patient
from src.reports.models import ClinicalReport
from src.studies.models import Study

pytestmark = pytest.mark.django_db


class TestSeedDemo:
    def test_creates_doctor_and_patient(self, capsys):
        call_command("seed_demo")
        assert User.objects.filter(email="medico@uao.edu.co", role=User.Role.DOCTOR).exists()
        assert Patient.objects.filter(cedula="10000001").exists()

    def test_creates_published_study(self, capsys):
        call_command("seed_demo")
        study = Study.objects.get()
        assert study.status == Study.Status.PUBLISHED
        assert study.prediction
        assert study.heatmap_image

    def test_creates_report(self, capsys):
        call_command("seed_demo")
        assert ClinicalReport.objects.count() == 1

    def test_is_idempotent(self, capsys):
        call_command("seed_demo")
        call_command("seed_demo")
        assert User.objects.count() == 2
        assert Patient.objects.count() == 1
        assert Study.objects.count() == 1

    def test_prints_credentials(self, capsys):
        call_command("seed_demo")
        output = capsys.readouterr().out
        assert "medico@uao.edu.co" in output
        assert "DemoUAO2026*" in output

    def test_portal_user_has_patient_role(self, capsys):
        call_command("seed_demo")
        portal = User.objects.get(cedula="10000001")
        assert portal.role == User.Role.PATIENT
