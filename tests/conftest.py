from __future__ import annotations

import io

import numpy as np
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid

from src.accounts.models import User
from src.patients.models import Patient
from src.reports.services import generate_report
from src.studies.services import create_study, publish_study


@pytest.fixture(autouse=True)
def test_environment(settings, tmp_path):
    media = tmp_path / "media"
    media.mkdir(parents=True, exist_ok=True)
    settings.MEDIA_ROOT = media
    settings.ML_DEMO_MODE = True
    settings.ML_MODEL_PATH = tmp_path / "artifacts" / "missing.h5"
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    yield


@pytest.fixture
def doctor(db):
    return User.objects.create_user(
        username="medico@uao.edu.co",
        email="medico@uao.edu.co",
        password="ClaveSegura2026*",
        first_name="Ana",
        last_name="Pardo",
        role=User.Role.DOCTOR,
        profession="Radiología",
        license_number="MED-001",
    )


@pytest.fixture
def other_doctor(db):
    return User.objects.create_user(
        username="otro@uao.edu.co",
        email="otro@uao.edu.co",
        password="ClaveSegura2026*",
        first_name="Luis",
        last_name="Rojas",
        role=User.Role.DOCTOR,
    )


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        username="admin@uao.edu.co",
        email="admin@uao.edu.co",
        password="ClaveSegura2026*",
        first_name="Admin",
        last_name="UAO",
    )


@pytest.fixture
def patient(db, doctor):
    return Patient.objects.create(
        cedula="10000001",
        first_name="Laura",
        last_name="Gómez",
        birth_date=timezone.localdate().replace(year=1992),
        sex=Patient.Sex.FEMALE,
        email="laura@example.com",
        phone="3001234567",
        consent_data=True,
        consent_email=True,
        created_by=doctor,
    )


@pytest.fixture
def other_patient(db, doctor):
    return Patient.objects.create(
        cedula="20000002",
        first_name="Carlos",
        last_name="Ruiz",
        birth_date=timezone.localdate().replace(year=1980),
        sex=Patient.Sex.MALE,
        email="carlos@example.com",
        consent_data=True,
        created_by=doctor,
    )


@pytest.fixture
def portal_user(db, patient):
    user = User.objects.create_user(
        username=patient.cedula,
        email=patient.email,
        password="ClaveSegura2026*",
        first_name=patient.first_name,
        last_name=patient.last_name,
        role=User.Role.PATIENT,
        cedula=patient.cedula,
    )
    patient.user = user
    patient.save(update_fields=["user", "updated_at"])
    return user


@pytest.fixture
def png_bytes():
    size = 128
    yy, xx = np.mgrid[0:size, 0:size]
    canvas = np.zeros((size, size, 3), dtype=np.uint8)
    canvas[..., 0] = np.clip(xx * 2, 0, 255)
    canvas[..., 1] = np.clip(yy * 2, 0, 255)
    circle = ((xx - 64) ** 2 + (yy - 64) ** 2) < 35**2
    canvas[circle] = (220, 180, 140)
    buffer = io.BytesIO()
    Image.fromarray(canvas, mode="RGB").save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def uploaded_image(png_bytes):
    return SimpleUploadedFile("radiografia.png", png_bytes, content_type="image/png")


@pytest.fixture
def dicom_path(tmp_path):
    def _make(
        value: int = 120,
        photometric: str = "MONOCHROME2",
        multi_frame: bool = False,
        slope: float | None = None,
        intercept: float | None = None,
    ):
        path = tmp_path / f"estudio-{photometric}-{multi_frame}-{value}.dcm"
        meta = FileMetaDataset()
        meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
        meta.MediaStorageSOPInstanceUID = generate_uid()
        meta.TransferSyntaxUID = ExplicitVRLittleEndian
        dataset = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
        dataset.PatientName = "Test^Paciente"
        dataset.Modality = "DX"
        dataset.PhotometricInterpretation = photometric
        dataset.SamplesPerPixel = 1
        dataset.BitsAllocated = 8
        dataset.BitsStored = 8
        dataset.HighBit = 7
        dataset.PixelRepresentation = 0
        if slope is not None:
            dataset.RescaleSlope = slope
        if intercept is not None:
            dataset.RescaleIntercept = intercept
        if multi_frame:
            row = np.linspace(0, value, 32, dtype=np.uint8)
            array = np.tile(row, (2, 32, 1))
            dataset.NumberOfFrames = 2
        else:
            row = np.linspace(0, value, 32, dtype=np.uint8)
            array = np.tile(row, (32, 1))
        dataset.Rows, dataset.Columns = array.shape[-2:]
        dataset.PixelData = array.tobytes()
        dataset.save_as(str(path), write_like_original=False)
        return path

    return _make


@pytest.fixture
def study(db, patient, doctor, uploaded_image):
    return create_study(patient=patient, user=doctor, uploaded_file=uploaded_image)


@pytest.fixture
def published_study(study, doctor):
    return publish_study(
        study,
        user=doctor,
        professional_impression="Opacidad focal en la base pulmonar derecha sin derrame.",
        recommendations="Control con radiografía en dos semanas y valoración clínica.",
    )


@pytest.fixture
def clinical_report(published_study, doctor):
    return generate_report(published_study, user=doctor)


@pytest.fixture
def doctor_client(client, doctor):
    client.force_login(doctor)
    return client


@pytest.fixture
def patient_client(client, portal_user):
    client.force_login(portal_user)
    return client
