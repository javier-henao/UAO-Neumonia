from __future__ import annotations

from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from src.accounts.models import User


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Usuario o correo electrónico",
        widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True}),
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    error_messages = {
        "invalid_login": "Usuario o contraseña incorrectos. Verifica tus datos e intenta de nuevo.",
        "inactive": "Esta cuenta está inactiva. Contacta al personal administrativo.",
    }


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "profession", "license_number"]
        labels = {
            "first_name": "Nombres",
            "last_name": "Apellidos",
            "profession": "Profesión",
            "license_number": "Registro profesional",
        }


class PortalAccessForm(UserCreationForm):
    """Crea la cuenta del portal para un paciente ya registrado."""

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name"]

    def __init__(self, *args, patient=None, **kwargs):
        self.patient = patient
        super().__init__(*args, **kwargs)
        if patient is not None:
            self.fields["username"].initial = patient.cedula
            self.fields["email"].initial = patient.email
            self.fields["first_name"].initial = patient.first_name
            self.fields["last_name"].initial = patient.last_name
        self.fields["username"].label = "Usuario"
        self.fields["email"].label = "Correo electrónico"

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PATIENT
        if self.patient is not None:
            user.cedula = self.patient.cedula
        if commit:
            user.save()
        return user


class ChangePasswordForm(PasswordChangeForm):
    pass
