from __future__ import annotations

import datetime as dt

from django import forms

from src.patients.models import Patient


class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = [
            "first_name",
            "last_name",
            "cedula",
            "birth_date",
            "sex",
            "email",
            "phone",
            "consent_data",
            "consent_email",
            "notes",
        ]
        widgets = {
            "birth_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "first_name": "Nombres",
            "last_name": "Apellidos",
            "cedula": "Cédula",
            "birth_date": "Fecha de nacimiento",
            "sex": "Sexo",
            "email": "Correo electrónico",
            "phone": "Teléfono",
            "consent_data": "Autoriza el tratamiento de sus datos clínicos",
            "consent_email": "Autoriza recibir el informe por correo electrónico",
            "notes": "Notas administrativas",
        }

    def clean_birth_date(self):
        value = self.cleaned_data.get("birth_date")
        if value and value > dt.date.today():
            raise forms.ValidationError("La fecha de nacimiento no puede estar en el futuro.")
        return value

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("consent_data"):
            self.add_error(
                "consent_data",
                "El paciente debe autorizar el tratamiento de datos para continuar.",
            )
        if cleaned.get("consent_email") and not cleaned.get("email"):
            self.add_error(
                "email",
                "Registra un correo electrónico para poder enviar el informe.",
            )
        return cleaned
