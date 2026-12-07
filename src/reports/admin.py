from django.contrib import admin

from src.reports.models import ClinicalReport, EmailDelivery


class EmailDeliveryInline(admin.TabularInline):
    model = EmailDelivery
    extra = 0
    readonly_fields = ["recipient", "status", "error", "created_by", "created_at", "sent_at"]
    can_delete = False


@admin.register(ClinicalReport)
class ClinicalReportAdmin(admin.ModelAdmin):
    list_display = ["title", "version", "study", "created_by", "created_at", "emailed_at"]
    list_filter = ["created_at", "emailed_at"]
    search_fields = ["study__patient__cedula", "title"]
    readonly_fields = ["sha256", "created_at", "emailed_at"]
    inlines = [EmailDeliveryInline]


@admin.register(EmailDelivery)
class EmailDeliveryAdmin(admin.ModelAdmin):
    list_display = ["recipient", "report", "status", "created_at", "sent_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["recipient", "report__study__patient__cedula"]
    readonly_fields = ["report", "recipient", "error", "created_by", "created_at", "sent_at"]
