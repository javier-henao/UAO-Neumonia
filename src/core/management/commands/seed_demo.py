"""Datos de demostración para pruebas locales y sustentación.

Genera una imagen sintética, no una radiografía real. El comando es idempotente:
si el usuario o el paciente ya existen, no los duplica.
"""

from __future__ import annotations

import cv2
import numpy as np
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from src.accounts.models import User
from src.patients.models import Patient
from src.reports.services import generate_report
from src.studies.services import create_study, publish_study

DOCTOR_EMAIL = "medico@uao.edu.co"
DOCTOR_PASSWORD = "DemoUAO2026*"
PATIENT_CEDULA = "10000001"
PATIENT_EMAIL = "paciente.demo@example.com"


def synthetic_chest_image(seed: int = 7) -> bytes:
    """Imagen sintética para la demo. No representa a una persona real."""
    rng = np.random.default_rng(seed)
    size = 512
    canvas = np.zeros((size, size), dtype=np.float32)

    yy, xx = np.mgrid[0:size, 0:size]
    center_y, center_x = size // 2, size // 2
    body = ((xx - center_x) / 190) ** 2 + ((yy - center_y) / 240) ** 2 <= 1
    canvas[body] = 70

    for offset in (-120, -80, -40, 0, 40, 80, 120):
        rib = np.abs(yy - (center_y + offset)) < 4
        canvas[rib & body] = 150

    spine = np.abs(xx - center_x) < 10
    canvas[spine & body] = 190

    left_lung = ((xx - (center_x - 85)) / 62) ** 2 + ((yy - center_y) / 150) ** 2 <= 1
    right_lung = ((xx - (center_x + 85)) / 62) ** 2 + ((yy - center_y) / 150) ** 2 <= 1
    canvas[left_lung] = 40
    canvas[right_lung] = 40

    focus = ((xx - (center_x + 70)) / 48) ** 2 + ((yy - (center_y + 30)) / 60) ** 2 <= 1
    canvas[focus] = 120

    noise = rng.normal(0, 6, (size, size)).astype(np.float32)
    canvas = np.clip(canvas + noise, 0, 255).astype(np.uint8)
    canvas = cv2.GaussianBlur(canvas, (3, 3), 0)
    success, encoded = cv2.imencode(".png", canvas)
    if not success:  # pragma: no cover
        raise RuntimeError("No fue posible generar la imagen sintética.")
    return encoded.tobytes()


class Command(BaseCommand):
    help = "Crea usuarios, un paciente y un estudio de demostración (idempotente)."

    def handle(self, *args, **options):
        doctor, created = User.objects.get_or_create(
            username=DOCTOR_EMAIL,
            defaults={
                "email": DOCTOR_EMAIL,
                "first_name": "Ana",
                "last_name": "Pardo",
                "role": User.Role.DOCTOR,
                "profession": "Radiología",
                "license_number": "DEMO-001",
                "is_staff": True,
            },
        )
        if created:
            doctor.set_password(DOCTOR_PASSWORD)
            doctor.save()
            self.stdout.write(self.style.SUCCESS(f"Médico creado: {DOCTOR_EMAIL}"))
        else:
            self.stdout.write("Médico ya existente; no se modifica la contraseña.")

        patient, patient_created = Patient.objects.get_or_create(
            cedula=PATIENT_CEDULA,
            defaults={
                "first_name": "Paciente",
                "last_name": "Demostración",
                "birth_date": timezone.localdate().replace(year=1990),
                "sex": Patient.Sex.FEMALE,
                "email": PATIENT_EMAIL,
                "consent_data": True,
                "consent_email": True,
                "created_by": doctor,
            },
        )
        if patient_created:
            self.stdout.write(self.style.SUCCESS(f"Paciente creado: {PATIENT_CEDULA}"))

        if not patient.user:
            portal, portal_created = User.objects.get_or_create(
                username=PATIENT_CEDULA,
                defaults={
                    "email": PATIENT_EMAIL,
                    "first_name": patient.first_name,
                    "last_name": patient.last_name,
                    "role": User.Role.PATIENT,
                    "cedula": patient.cedula,
                },
            )
            if portal_created:
                portal.set_password(DOCTOR_PASSWORD)
                portal.save()
            patient.user = portal
            patient.save(update_fields=["user", "updated_at"])
            self.stdout.write(self.style.SUCCESS("Acceso al portal creado."))

        if not patient.studies.exists():
            upload = SimpleUploadedFile(
                "radiografia-demo.png",
                synthetic_chest_image(),
                content_type="image/png",
            )
            study = create_study(patient=patient, user=doctor, uploaded_file=upload)
            publish_study(
                study,
                user=doctor,
                professional_impression=(
                    "Estudio de demostración. Opacidad focal en la base pulmonar "
                    "derecha, sin derrame evidente. Correlacionar con la clínica."
                ),
                recommendations=(
                    "Llevar el informe a consulta médica. Si hay fiebre o "
                    "dificultad respiratoria, acudir a urgencias. Este documento "
                    "es educativo y no reemplaza una lectura radiológica."
                ),
            )
            generate_report(study, user=doctor)
            self.stdout.write(self.style.SUCCESS(f"Estudio creado: {study.pk}"))
        else:
            study = patient.studies.first()
            self.stdout.write("El paciente ya tiene estudios; no se duplican.")

        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING("Credenciales de demostración"))
        self.stdout.write(f"Profesional: {DOCTOR_EMAIL} / {DOCTOR_PASSWORD}")
        self.stdout.write(f"Paciente:    {PATIENT_CEDULA} / {DOCTOR_PASSWORD}")
        self.stdout.write(f"Estudio:     /estudios/{study.pk}/")
