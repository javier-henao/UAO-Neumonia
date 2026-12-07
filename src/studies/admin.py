from django.contrib import admin

from src.studies.models import Study, StudyEvent


class StudyEventInline(admin.TabularInline):
    model = StudyEvent
    extra = 0
    readonly_fields = ["kind", "actor", "detail", "ip_address", "user_agent", "created_at"]
    can_delete = False


@admin.register(Study)
class StudyAdmin(admin.ModelAdmin):
    list_display = [
        "short_id",
        "patient",
        "study_date",
        "prediction",
        "probability",
        "status",
        "predictor_mode",
    ]
    list_filter = ["status", "prediction", "predictor_mode", "study_date"]
    search_fields = ["patient__cedula", "patient__first_name", "patient__last_name", "id"]
    readonly_fields = [
        "id",
        "image_sha256",
        "model_version",
        "predictor_mode",
        "inference_seconds",
        "created_at",
        "updated_at",
        "published_at",
    ]
    inlines = [StudyEventInline]

    @admin.display(description="ID")
    def short_id(self, obj):
        return str(obj.pk)[:8]


@admin.register(StudyEvent)
class StudyEventAdmin(admin.ModelAdmin):
    list_display = ["created_at", "study", "kind", "actor"]
    list_filter = ["kind", "created_at"]
    search_fields = ["study__patient__cedula", "actor__email"]
    readonly_fields = ["study", "kind", "actor", "detail", "ip_address", "user_agent", "created_at"]
