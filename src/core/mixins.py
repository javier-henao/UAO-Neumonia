from __future__ import annotations

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


class RoleRequiredMixin:
    """Restringe una vista a un rol, redirigiendo a login si no hay sesión."""

    required_role: str | None = None
    permission_denied_message = "No tienes permisos para acceder a esta sección."

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"/cuenta/entrar/?next={request.path}")
        if self.required_role == "doctor" and not request.user.is_doctor:
            raise PermissionDenied(self.permission_denied_message)
        if self.required_role == "patient" and not request.user.is_patient:
            raise PermissionDenied(self.permission_denied_message)
        return super().dispatch(request, *args, **kwargs)


class DoctorRequiredMixin(RoleRequiredMixin):
    required_role = "doctor"


class PatientRequiredMixin(RoleRequiredMixin):
    required_role = "patient"


def doctor_required(view_func):
    """Decorador equivalente a DoctorRequiredMixin para vistas basadas en función."""

    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"/cuenta/entrar/?next={request.path}")
        if not request.user.is_doctor:
            raise PermissionDenied("No tienes permisos para acceder a esta sección.")
        return view_func(request, *args, **kwargs)

    return wrapper


def patient_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"/cuenta/entrar/?next={request.path}")
        if not request.user.is_patient:
            raise PermissionDenied("Esta sección es exclusiva para pacientes.")
        return view_func(request, *args, **kwargs)

    return wrapper
