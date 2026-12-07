from __future__ import annotations

from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

cedula_validator = RegexValidator(
    regex=r"^\d{5,15}$",
    message="La cédula debe contener entre 5 y 15 dígitos, sin puntos ni espacios.",
)


class User(AbstractUser):
    """Usuario único para personal clínico y pacientes del portal."""

    class Role(models.TextChoices):
        DOCTOR = "doctor", "Profesional de salud"
        PATIENT = "patient", "Paciente"
        ADMIN = "admin", "Administración"

    email = models.EmailField("correo electrónico", unique=True)
    role = models.CharField("rol", max_length=16, choices=Role.choices, default=Role.DOCTOR)
    cedula = models.CharField(
        "cédula",
        max_length=15,
        blank=True,
        validators=[cedula_validator],
        help_text="Obligatoria para pacientes con acceso al portal.",
    )
    profession = models.CharField("profesión", max_length=120, blank=True)
    license_number = models.CharField("registro profesional", max_length=60, blank=True)

    REQUIRED_FIELDS = ["email", "first_name", "last_name"]

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        ordering = ["last_name", "first_name"]

    def __str__(self) -> str:
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_doctor(self) -> bool:
        return self.role in {self.Role.DOCTOR, self.Role.ADMIN} or bool(self.is_superuser)

    @property
    def is_patient(self) -> bool:
        return self.role == self.Role.PATIENT

    @property
    def display_name(self) -> str:
        return str(self.get_full_name() or self.username)
