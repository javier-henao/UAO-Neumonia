from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from src.accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["username", "email", "first_name", "last_name", "role", "cedula", "is_staff"]
    list_filter = ["role", "is_staff", "is_superuser", "is_active"]
    search_fields = ["username", "email", "first_name", "last_name", "cedula"]
    fieldsets = [
        *BaseUserAdmin.fieldsets,
        (
            "Perfil clínico",
            {"fields": ("role", "cedula", "profession", "license_number")},
        ),
    ]
    add_fieldsets = [
        *BaseUserAdmin.add_fieldsets,
        (
            "Perfil clínico",
            {"fields": ("email", "role", "cedula", "profession", "license_number")},
        ),
    ]
