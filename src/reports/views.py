from __future__ import annotations

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from src.core.mixins import doctor_required
from src.reports.forms import EmailReportForm
from src.reports.models import ClinicalReport
from src.reports.services import (
    ReportError,
    email_backend_is_console,
    generate_report,
    send_report_email,
)
from src.studies.models import Study, StudyEvent
from src.studies.services import record_event


def _visible_report(request, pk, version: int) -> ClinicalReport:
    report = get_object_or_404(
        ClinicalReport.objects.select_related("study__patient"), study_id=pk, version=version
    )
    if not report.study.can_be_viewed_by(request.user):
        record_event(
            report.study,
            StudyEvent.Kind.ACCESS_DENIED,
            actor=request.user,
            request=request,
        )
        raise PermissionDenied("No tienes acceso a este informe.")
    return report


@doctor_required
def report_list(request):
    reports = ClinicalReport.objects.select_related("study__patient", "created_by")
    query = (request.GET.get("q") or "").strip()
    if query:
        reports = reports.filter(
            Q(study__patient__cedula__icontains=query)
            | Q(study__patient__first_name__icontains=query)
            | Q(study__patient__last_name__icontains=query)
        )
    paginator = Paginator(reports, 20)
    page = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "reports/list.html",
        {"page_obj": page, "reports": page.object_list, "query": query, "total": paginator.count},
    )


@doctor_required
@require_http_methods(["POST"])
def report_generate(request, pk):
    study = get_object_or_404(Study, pk=pk)
    if not study.can_be_viewed_by(request.user):
        raise PermissionDenied
    reprint = request.POST.get("reprint") == "on"
    try:
        report = generate_report(study, user=request.user, request=request, reprint=reprint)
    except ReportError as exc:
        messages.error(request, str(exc))
        return redirect("studies:detail", pk=study.pk)
    messages.success(request, f"Informe v{report.version} generado.")
    return redirect("reports:download", pk=study.pk, version=report.version)


@require_http_methods(["GET"])
def report_download(request, pk, version: int):
    report = _visible_report(request, pk, version)
    latest = report.study.reports.order_by("-version").values_list("version", flat=True).first()
    kind = StudyEvent.Kind.DOWNLOADED if version == latest else StudyEvent.Kind.REPRINTED
    record_event(
        report.study,
        kind,
        actor=request.user,
        request=request,
        detail={"version": version, "sha256": report.sha256},
    )
    try:
        with report.pdf_file.open("rb") as handle:
            content = handle.read()
    except FileNotFoundError as exc:  # pragma: no cover - almacenamiento externo
        raise Http404("El archivo del informe no está disponible.") from exc
    return FileResponse(
        ContentFile(content),
        content_type="application/pdf",
        as_attachment=True,
        filename=f"{report.study.patient.cedula}.pdf",
    )


@doctor_required
def report_email(request, pk, version: int):
    report = _visible_report(request, pk, version)
    form = EmailReportForm(
        request.POST or None,
        report=report,
    )
    if request.method == "POST" and form.is_valid():
        try:
            delivery = send_report_email(report, user=request.user, request=request)
        except ReportError as exc:
            messages.error(request, str(exc))
        else:
            if delivery.status == "simulated":
                messages.warning(
                    request,
                    "Correo simulado: el backend de desarrollo lo imprime en la consola "
                    "y no lo envía a Internet. Configura SMTP para una entrega real.",
                )
            else:
                messages.success(request, f"Informe enviado a {report.study.patient.email}.")
            return redirect("studies:detail", pk=report.study_id)
    return render(
        request,
        "reports/email.html",
        {
            "report": report,
            "form": form,
            "study": report.study,
            "simulated": email_backend_is_console(),
        },
    )
