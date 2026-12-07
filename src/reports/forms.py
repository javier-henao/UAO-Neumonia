from __future__ import annotations

from django import forms

from src.reports.services import can_email
from src.studies.models import Study


class GenerateReportForm(forms.Form):
    reprint = forms.BooleanField(label="Generar una nueva versión (reimpresión)", required=False)


class EmailReportForm(forms.Form):
    recipient = forms.EmailField(label="Enviar a", disabled=True)
    confirm = forms.BooleanField(
        label="Confirmo que el paciente autorizó recibir este informe por correo",
        required=True,
    )

    def __init__(self, *args, report=None, **kwargs):
        self.report = report
        super().__init__(*args, **kwargs)
        if report is not None:
            self.fields["recipient"].initial = report.study.patient.email

    def clean(self):
        cleaned = super().clean()
        if self.report is not None:
            allowed, reason = can_email(self.report)
            if not allowed:
                raise forms.ValidationError(reason)
        return cleaned


class StudyFilterForm(forms.Form):
    query = forms.CharField(label="Buscar", required=False, max_length=80)
    status = forms.ChoiceField(
        label="Estado",
        required=False,
        choices=[("", "Todos"), *Study.Status.choices],
    )
