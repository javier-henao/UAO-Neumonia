from __future__ import annotations

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from src.core.mixins import doctor_required
from src.ml.ui import from_study
from src.patients.models import Patient
from src.studies.forms import PublishStudyForm, StudyUploadForm
from src.studies.models import Study, StudyEvent
from src.studies.services import (
    InvalidUpload,
    StudyError,
    create_study,
    publish_study,
    record_event,
)


@doctor_required
def study_create(request):
    preselected = None
    cedula = (request.GET.get("cedula") or request.POST.get("cedula") or "").strip()
    if cedula:
        preselected = Patient.objects.filter(cedula=cedula).first()
    form = StudyUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        patient = Patient.objects.filter(cedula=cedula).first() if cedula else None
        if form.is_valid() and patient is not None:
            try:
                study = create_study(
                    patient=patient,
                    user=request.user,
                    uploaded_file=form.cleaned_data["image"],
                    study_date=form.cleaned_data.get("study_date") or timezone.localdate(),
                )
            except InvalidUpload as exc:
                form.add_error("image", str(exc))
            except StudyError as exc:
                form.add_error(None, str(exc))
            else:
                if study.prediction:
                    messages.success(request, "Estudio procesado. Revisa el resultado.")
                else:
                    messages.warning(
                        request,
                        "El estudio se guardó, pero la inferencia no pudo completarse. "
                        "Revisa las notas del estudio.",
                    )
                return redirect("studies:detail", pk=study.pk)
        elif form.is_valid():
            messages.error(
                request,
                "Selecciona un paciente registrado antes de subir la imagen.",
            )
    return render(
        request,
        "studies/create.html",
        {"form": form, "patient": preselected, "cedula": cedula},
    )


def _get_visible_study(request, pk) -> Study:
    study = get_object_or_404(
        Study.objects.select_related("patient", "created_by", "published_by"), pk=pk
    )
    if not study.can_be_viewed_by(request.user):
        record_event(study, StudyEvent.Kind.ACCESS_DENIED, actor=request.user, request=request)
        raise PermissionDenied("No tienes acceso a este estudio.")
    return study


@require_http_methods(["GET"])
def study_detail(request, pk):
    if not request.user.is_authenticated:
        return redirect(f"{reverse('accounts:login')}?next={request.path}")
    study = _get_visible_study(request, pk)
    reports = study.reports.select_related("created_by") if request.user.is_doctor else []
    if request.user.is_doctor:
        record_event(study, StudyEvent.Kind.VIEWED, actor=request.user, request=request)
        publish_form = PublishStudyForm(instance=study)
    else:
        record_event(study, StudyEvent.Kind.VIEWED, actor=request.user, request=request)
        publish_form = None
    return render(
        request,
        "studies/detail.html",
        {
            "study": study,
            "presentation": from_study(study),
            "events": study.events.select_related("actor")[:20],
            "reports": reports,
            "publish_form": publish_form,
        },
    )


@doctor_required
def study_publish(request, pk):
    study = get_object_or_404(Study, pk=pk)
    if request.method != "POST":
        return redirect("studies:detail", pk=study.pk)
    form = PublishStudyForm(request.POST, instance=study)
    if form.is_valid():
        try:
            publish_study(
                study,
                user=request.user,
                professional_impression=form.cleaned_data["professional_impression"],
                recommendations=form.cleaned_data["recommendations"],
                request=request,
            )
        except StudyError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                "Informe publicado. Ya está disponible para el paciente y para generar el PDF.",
            )
    else:
        messages.error(request, "Revisa la impresión diagnóstica y las recomendaciones.")
    return redirect("studies:detail", pk=study.pk)


def study_file(request, pk, kind: str):
    if not request.user.is_authenticated:
        return redirect(f"{reverse('accounts:login')}?next={request.path}")
    study = _get_visible_study(request, pk)
    if kind == "original":
        field = study.original_image
        content_type = "application/octet-stream"
        filename = study.original_image.name.rsplit("/", 1)[-1]
    elif kind == "heatmap":
        field = study.heatmap_image
        content_type = "image/png"
        filename = "mapa-calor.png"
    else:  # pragma: no cover - la URL no ofrece otros valores
        raise Http404
    if not field:
        raise Http404
    with field.open("rb") as handle:
        content = handle.read()
    return FileResponse(
        ContentFile(content),
        content_type=content_type,
        as_attachment=False,
        filename=filename,
    )
