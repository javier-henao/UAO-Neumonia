from __future__ import annotations

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

cedula_validator = RegexValidator(
    regex=r"^\d{5,15}$",
    message="La cédula debe contener entre 5 y 15 dígitos, sin puntos ni espacios.",
)


class Patient(models.Model):
    """Persona atendida. Puede existir sin cuenta de portal."""

    class Sex(models.TextChoices):
        FEMALE = "F", "Femenino"
        MALE = "M", "Masculino"
        OTHER = "O", "Otro / no declara"

    cedula = models.CharField(
        "cédula",
        max_length=15,
        unique=True,
        validators=[cedula_validator],
        db_index=True,
    )
    first_name = models.CharField("nombres", max_length=120)
    last_name = models.CharField("apellidos", max_length=120)
    birth_date = models.DateField("fecha de nacimiento", null=True, blank=True)
    sex = models.CharField("sexo", max_length=1, choices=Sex.choices, blank=True)
    email = models.EmailField("correo electrónico", blank=True)
    phone = models.CharField("teléfono", max_length=30, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_profile",
        verbose_name="cuenta del portal",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="patients_created",
        verbose_name="registrado por",
    )
    consent_data = models.BooleanField(
        "consentimiento de tratamiento de datos",
        default=False,
    )
    consent_email = models.BooleanField(
        "autoriza envío de informes por correo",
        default=False,
    )
    notes = models.TextField("notas administrativas", blank=True)
    created_at = models.DateTimeField("creado", auto_now_add=True)
    updated_at = models.DateTimeField("actualizado", auto_now=True)

    class Meta:
        verbose_name = "paciente"
        verbose_name_plural = "pacientes"
        ordering = ["last_name", "first_name"]
        indexes = [models.Index(fields=["last_name", "first_name"])]

    def __str__(self) -> str:
        return f"{self.full_name} — {self.cedula}"

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def age(self) -> int | None:
        if not self.birth_date:
            return None
        today = timezone.localdate()
        return (
            today.year
            - self.birth_date.year
            - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
        )

    @property
    def age_display(self) -> str:
        age = self.age
        return f"{age} años" if age is not None else "Sin fecha de nacimiento"

    def get_absolute_url(self) -> str:
        return reverse("patients:detail", args=[self.cedula])

    def save(self, *args, **kwargs):
        self.cedula = (self.cedula or "").strip()
        self.first_name = self.first_name.strip()
        self.last_name = self.last_name.strip()
        self.email = (self.email or "").strip().lower()
        super().save(*args, **kwargs)
