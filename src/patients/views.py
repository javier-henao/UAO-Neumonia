from __future__ import annotations

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from src.accounts.forms import PortalAccessForm
from src.core.mixins import doctor_required, patient_required
from src.patients.forms import PatientForm
from src.patients.models import Patient


@doctor_required
def patient_list(request):
    query = (request.GET.get("q") or "").strip()
    patients = (
        Patient.objects.select_related("user", "created_by")
        .annotate(study_count=Count("studies"))
        .order_by("last_name", "first_name")
    )
    if query:
        patients = patients.filter(
            Q(cedula__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
        )
    paginator = Paginator(patients, 20)
    page = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "patients/list.html",
        {"page_obj": page, "patients": page.object_list, "query": query, "total": paginator.count},
    )


@doctor_required
def patient_create(request):
    form = PatientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        patient = form.save(commit=False)
        patient.created_by = request.user
        patient.save()
        messages.success(request, f"Paciente {patient.full_name} registrado.")
        return redirect("patients:detail", cedula=patient.cedula)
    return render(request, "patients/form.html", {"form": form, "mode": "create"})


@doctor_required
def patient_detail(request, cedula: str):
    patient = get_object_or_404(Patient, cedula=cedula)
    studies = patient.studies.select_related("created_by").all()
    portal_form = PortalAccessForm(patient=patient)
    return render(
        request,
        "patients/detail.html",
        {"patient": patient, "studies": studies, "portal_form": portal_form},
    )


@doctor_required
def patient_edit(request, cedula: str):
    patient = get_object_or_404(Patient, cedula=cedula)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Datos del paciente actualizados.")
        return redirect("patients:detail", cedula=patient.cedula)
    return render(
        request,
        "patients/form.html",
        {"form": form, "mode": "edit", "patient": patient},
    )


@doctor_required
def patient_portal_access(request, cedula: str):
    patient = get_object_or_404(Patient, cedula=cedula)
    if request.method != "POST":
        return redirect("patients:detail", cedula=cedula)
    if patient.user_id:
        messages.info(request, "Este paciente ya tiene acceso al portal.")
        return redirect("patients:detail", cedula=cedula)
    form = PortalAccessForm(request.POST, patient=patient)
    if form.is_valid():
        user = form.save()
        patient.user = user
        patient.save(update_fields=["user", "updated_at"])
        messages.success(
            request,
            "Acceso al portal creado. Comparte la contraseña por un canal seguro.",
        )
    else:
        messages.error(
            request,
            "No fue posible crear el acceso. Revisa los datos y vuelve a intentarlo.",
        )
    return redirect("patients:detail", cedula=cedula)


@patient_required
def portal_history(request):
    patient = get_object_or_404(Patient, user=request.user)
    studies = patient.studies.filter(status="published").select_related("published_by")
    return render(
        request,
        "patients/portal_history.html",
        {"patient": patient, "studies": studies},
    )


@patient_required
def portal_profile(request):
    patient = get_object_or_404(Patient, user=request.user)
    return render(request, "patients/portal_profile.html", {"patient": patient})
