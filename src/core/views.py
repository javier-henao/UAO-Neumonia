from __future__ import annotations

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from src.patients.models import Patient
from src.studies.models import Study, StudyEvent


def landing(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    return render(request, "core/landing.html")


def about(request):
    return render(request, "core/about.html")


def patients_info(request):
    return render(request, "core/patients_info.html")


def privacy(request):
    return render(request, "core/privacy.html")


@never_cache
def dashboard(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if request.user.is_patient:
        return redirect("patients:portal_history")
    if not request.user.is_doctor:
        return redirect("accounts:login")

    context = {
        "patient_count": Patient.objects.count(),
        "study_count": Study.objects.count(),
        "published_count": Study.objects.filter(status=Study.Status.PUBLISHED).count(),
        "pending_count": Study.objects.exclude(status=Study.Status.PUBLISHED).count(),
        "recent_studies": Study.objects.select_related("patient", "created_by")[:8],
        "recent_events": StudyEvent.objects.select_related("study__patient", "actor")[:10],
    }
    return render(request, "core/dashboard.html", context)


@require_GET
def health(request):
    from django.db import connection

    from src.ml.load_model import model_exists

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        database_ok = True
    except Exception:  # pragma: no cover - depende del entorno
        database_ok = False
    payload = {
        "status": "ok" if database_ok else "degraded",
        "database": "ok" if database_ok else "error",
        "demo_mode": bool(settings.ML_DEMO_MODE),
        "model_available": model_exists(),
        "version": "0.2.0",
    }
    return JsonResponse(payload, status=200 if database_ok else 503)


def error_403(request, exception=None):
    return render(request, "core/403.html", status=403)


def error_404(request, exception=None):
    return render(request, "core/404.html", status=404)


def error_500(request):
    return render(request, "core/500.html", status=500)
