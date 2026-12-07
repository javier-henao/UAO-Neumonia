from __future__ import annotations

from django import forms
from django.core.exceptions import ValidationError

from src.studies.models import Study


class StudyUploadForm(forms.Form):
    image = forms.FileField(
        label="Radiografía de tórax",
        help_text="Formatos DICOM (.dcm), JPEG o PNG. Tamaño máximo 15 MB.",
        widget=forms.ClearableFileInput(attrs={"accept": ".dcm,.dicom,.jpg,.jpeg,.png"}),
    )
    study_date = forms.DateField(
        label="Fecha del estudio",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def clean_image(self):
        uploaded = self.cleaned_data["image"]
        from src.studies.services import InvalidUpload, validate_upload

        try:
            validate_upload(uploaded)
        except InvalidUpload as exc:
            raise ValidationError(str(exc)) from exc
        return uploaded


class PublishStudyForm(forms.ModelForm):
    class Meta:
        model = Study
        fields = ["professional_impression", "recommendations"]
        widgets = {
            "professional_impression": forms.Textarea(attrs={"rows": 5}),
            "recommendations": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {
            "professional_impression": "Impresión diagnóstica",
            "recommendations": "Recomendaciones para el paciente",
        }

    def clean_professional_impression(self):
        value = (self.cleaned_data.get("professional_impression") or "").strip()
        if len(value) < 20:
            raise ValidationError("Describe la impresión diagnóstica con al menos 20 caracteres.")
        return value

    def clean_recommendations(self):
        value = (self.cleaned_data.get("recommendations") or "").strip()
        if len(value) < 15:
            raise ValidationError("Escribe recomendaciones de al menos 15 caracteres.")
        return value
