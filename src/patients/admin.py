from django.contrib import admin

from src.patients.models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ["cedula", "last_name", "first_name", "birth_date", "email", "user"]
    search_fields = ["cedula", "first_name", "last_name", "email"]
    list_filter = ["sex", "consent_data", "consent_email"]
    autocomplete_fields = ["user"]
    readonly_fields = ["created_at", "updated_at"]
