from __future__ import annotations

import numpy as np
import pytest

from src.ml import load_model as model_loader
from src.ml.grad_cam import (
    GradCAMError,
    apply_colormap,
    normalize_heatmap,
    overlay_heatmap,
    saliency_heatmap,
)
from src.ml.integrator import (
    DemoPredictor,
    TensorFlowPredictor,
    analyze,
    analyze_path,
    get_predictor,
    softmax,
)
from src.ml.preprocess_img import (
    PreprocessError,
    apply_clahe,
    display_image,
    preprocess_image,
    resize,
    to_grayscale,
)
from src.ml.read_img import ImageReadError, read_dicom, read_image, read_jpeg, sha256_of_file
from src.ml.ui import build_presentation, explanation_label, from_study, mode_label

pytestmark = pytest.mark.django_db


class TestReadImage:
    def test_sha256_of_file(self, tmp_path):
        path = tmp_path / "archivo.bin"
        path.write_bytes(b"contenido")
        assert sha256_of_file(path) == sha256_of_file(path)
        assert len(sha256_of_file(path)) == 64

    def test_read_png(self, tmp_path, png_bytes):
        path = tmp_path / "imagen.png"
        path.write_bytes(png_bytes)
        loaded = read_image(path)
        assert loaded.array.shape[2] == 3
        assert loaded.array.dtype == np.uint8
        assert loaded.modality == "JPEG/PNG"

    def test_read_jpeg(self, tmp_path):
        import cv2

        array = np.zeros((32, 32, 3), dtype=np.uint8)
        array[:, :, 1] = 200
        success, encoded = cv2.imencode(".jpg", array)
        assert success
        path = tmp_path / "imagen.jpg"
        path.write_bytes(encoded.tobytes())
        loaded = read_image(path)
        assert loaded.array.shape == (32, 32, 3)

    def test_sha_matches_file(self, tmp_path, png_bytes):
        path = tmp_path / "imagen.png"
        path.write_bytes(png_bytes)
        loaded = read_image(path)
        assert loaded.sha256 == sha256_of_file(path)

    def test_missing_file(self, tmp_path):
        with pytest.raises(ImageReadError, match="no existe"):
            read_image(tmp_path / "no.png")

    def test_unsupported_extension(self, tmp_path):
        path = tmp_path / "archivo.bmp"
        path.write_bytes(b"BM")
        with pytest.raises(ImageReadError, match="Formato"):
            read_image(path)

    def test_invalid_jpeg(self, tmp_path):
        path = tmp_path / "rota.png"
        path.write_bytes(b"no-es-una-imagen")
        with pytest.raises(ImageReadError):
            read_jpeg(path)

    def test_read_dicom_monochrome2(self, dicom_path):
        array = read_dicom(dicom_path(value=120))
        assert array.shape == (32, 32, 3)
        assert array[0, 0].mean() == pytest.approx(0, abs=2)
        assert array[-1, -1].mean() == pytest.approx(255, abs=2)

    def test_read_dicom_monochrome1_is_inverted(self, dicom_path):
        normal = read_dicom(dicom_path(value=120, photometric="MONOCHROME2"))
        inverted = read_dicom(dicom_path(value=120, photometric="MONOCHROME1"))
        assert inverted[0, 0].mean() > normal[0, 0].mean()

    def test_read_dicom_multiframe_uses_first(self, dicom_path):
        array = read_dicom(dicom_path(value=90, multi_frame=True))
        assert array.shape == (32, 32, 3)

    def test_read_dicom_with_rescale(self, dicom_path):
        array = read_dicom(dicom_path(value=50, slope=2.0, intercept=10.0))
        assert array.shape == (32, 32, 3)
        assert np.isfinite(array).all()

    def test_read_invalid_dicom(self, tmp_path):
        path = tmp_path / "falso.dcm"
        path.write_text("texto plano")
        with pytest.raises(ImageReadError):
            read_image(path)

    def test_read_image_dicom_modality(self, dicom_path):
        loaded = read_image(dicom_path())
        assert loaded.modality == "DICOM"


class TestPreprocess:
    def test_output_contract(self, png_bytes):
        array = read_image_bytes(png_bytes)
        batch = preprocess_image(array)
        assert batch.shape == (1, 512, 512, 1)
        assert batch.dtype == np.float32
        assert 0.0 <= batch.min() <= batch.max() <= 1.0

    def test_custom_size(self, png_bytes):
        array = read_image_bytes(png_bytes)
        batch = preprocess_image(array, size=64)
        assert batch.shape == (1, 64, 64, 1)

    def test_none_input(self):
        with pytest.raises(PreprocessError):
            preprocess_image(None)

    def test_rejects_nan(self):
        image = np.full((32, 32), np.nan, dtype=np.float32)
        with pytest.raises(PreprocessError, match="finit"):
            preprocess_image(image)

    def test_rejects_infinite(self):
        image = np.full((32, 32), np.inf, dtype=np.float32)
        with pytest.raises(PreprocessError, match="finit"):
            preprocess_image(image)

    def test_rejects_empty_array(self):
        image = np.empty((0, 32), dtype=np.uint8)
        with pytest.raises(PreprocessError, match="vacía"):
            preprocess_image(image)

    def test_output_is_finite(self, png_bytes):
        batch = preprocess_image(read_image_bytes(png_bytes))
        assert np.isfinite(batch).all()

    def test_invalid_size(self, png_bytes):
        array = read_image_bytes(png_bytes)
        with pytest.raises(PreprocessError):
            preprocess_image(array, size=0)

    def test_to_grayscale_2d(self):
        array = np.zeros((10, 10), dtype=np.uint8)
        assert to_grayscale(array).shape == (10, 10)

    def test_to_grayscale_single_channel(self):
        array = np.zeros((10, 10, 1), dtype=np.uint8)
        assert to_grayscale(array).shape == (10, 10)

    def test_to_grayscale_rgb(self):
        array = np.zeros((10, 10, 3), dtype=np.uint8)
        assert to_grayscale(array).shape == (10, 10)

    def test_to_grayscale_invalid(self):
        with pytest.raises(PreprocessError):
            to_grayscale(np.zeros((10,)))

    def test_resize(self, png_bytes):
        array = read_image_bytes(png_bytes)
        assert resize(array, 32).shape == (32, 32, 3)

    def test_clahe_range(self, png_bytes):
        gray = to_grayscale(read_image_bytes(png_bytes))
        enhanced = apply_clahe(gray)
        assert enhanced.dtype == np.uint8
        assert enhanced.shape == gray.shape

    def test_display_2d(self):
        array = np.zeros((20, 20), dtype=np.uint8)
        displayed = display_image(array, size=20)
        assert displayed.shape == (20, 20, 3)

    def test_display_rgb(self, png_bytes):
        displayed = display_image(read_image_bytes(png_bytes), size=20)
        assert displayed.shape == (20, 20, 3)


def read_image_bytes(data: bytes) -> np.ndarray:
    import io

    from PIL import Image

    return np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))


class TestGradCam:
    def test_normalize_heatmap(self):
        result = normalize_heatmap(np.array([[0.0, 5.0], [10.0, 2.0]]))
        assert result.max() == pytest.approx(1.0)
        assert result.min() == 0.0

    def test_normalize_zero_map(self):
        result = normalize_heatmap(np.zeros((4, 4)))
        assert result.sum() == 0

    def test_normalize_negative_map(self):
        result = normalize_heatmap(np.array([[-2.0, -1.0]]))
        assert result.sum() == 0

    def test_saliency_shape_and_range(self, png_bytes):
        heatmap = saliency_heatmap(read_image_bytes(png_bytes))
        assert heatmap.shape == (512, 512)
        assert 0.0 <= heatmap.min() <= heatmap.max() <= 1.0

    def test_saliency_is_deterministic(self, png_bytes):
        array = read_image_bytes(png_bytes)
        assert np.allclose(saliency_heatmap(array), saliency_heatmap(array))

    def test_overlay_shape(self, png_bytes):
        array = read_image_bytes(png_bytes)
        overlay = overlay_heatmap(array, saliency_heatmap(array))
        assert overlay.shape == (512, 512, 3)
        assert overlay.dtype == np.uint8

    def test_overlay_alpha_validation(self, png_bytes):
        array = read_image_bytes(png_bytes)
        with pytest.raises(GradCAMError):
            overlay_heatmap(array, saliency_heatmap(array), alpha=1.5)

    def test_apply_colormap(self):
        heatmap = np.zeros((32, 32))
        heatmap[16, 16] = 1.0
        colored = apply_colormap(heatmap)
        assert colored.shape == (512, 512, 3)

    def test_no_gradcam_without_tensorflow(self):
        from src.ml.grad_cam import make_gradcam_heatmap

        class FakeModel:
            def get_layer(self, name):
                raise ValueError("no está")

        with pytest.raises(GradCAMError):
            make_gradcam_heatmap(np.zeros((1, 512, 512, 1)), FakeModel(), layer_name="no-existe")

    def test_missing_layer(self):
        pytest.importorskip("tensorflow")
        from src.ml import grad_cam

        class FakeModel:
            def get_layer(self, name):
                raise ValueError("no está")

        with pytest.raises(GradCAMError, match="capa"):
            grad_cam.make_gradcam_heatmap(np.zeros((1, 512, 512, 1)), FakeModel(), "x")


class TestModelLoader:
    def test_model_exists_false(self, tmp_path):
        assert model_loader.model_exists(tmp_path / "no.h5") is False

    def test_model_version_missing(self, tmp_path):
        with pytest.raises(OSError):
            model_loader.model_version(tmp_path / "no.h5")

    def test_load_model_missing(self, tmp_path, settings):
        settings.ML_MODEL_PATH = tmp_path / "no.h5"
        with pytest.raises(model_loader.ModelUnavailable, match="No se encontraron"):
            model_loader.load_model()

    def test_model_info_labels(self, tmp_path):
        info = model_loader.model_info(tmp_path / "no.h5")
        assert info.labels == ("bacterial", "normal", "viral")
        assert info.version == "sin-pesos"

    def test_clear_cache(self):
        model_loader.clear_cache()

    def test_label_translation(self):
        assert model_loader.LABEL_ES["normal"] == "Sin neumonía"


class TestIntegrator:
    def test_softmax_sums_to_one(self):
        result = softmax({"a": 1.0, "b": 2.0, "c": 3.0})
        assert sum(result.values()) == pytest.approx(1.0)

    def test_softmax_handles_nan(self):
        result = softmax({"a": float("nan"), "b": 1.0})
        assert sum(result.values()) == pytest.approx(1.0)

    def test_softmax_empty(self):
        assert softmax({}) == {}

    def test_demo_predictor_contract(self, png_bytes):
        prediction = DemoPredictor().predict(read_image_bytes(png_bytes))
        assert prediction.label in {"bacterial", "normal", "viral"}
        assert 0.0 <= prediction.probability <= 1.0
        assert prediction.scores[prediction.label] == prediction.probability
        assert prediction.overlay.shape == (512, 512, 3)
        assert prediction.heatmap.shape == (512, 512)

    def test_demo_predictor_metadata(self, png_bytes):
        prediction = DemoPredictor().predict(read_image_bytes(png_bytes))
        assert prediction.mode == "demo"
        assert prediction.is_demo is True
        assert prediction.explanation_kind == "reference"
        assert prediction.explanation_label.startswith("Mapa de referencia")
        assert prediction.warnings

    def test_demo_predictor_is_deterministic(self, png_bytes):
        array = read_image_bytes(png_bytes)
        first = DemoPredictor().predict(array)
        second = DemoPredictor().predict(array)
        assert first.label == second.label
        assert first.probability == second.probability

    def test_probability_percent_format(self, png_bytes):
        prediction = DemoPredictor().predict(read_image_bytes(png_bytes))
        assert prediction.probability_percent.endswith("%")

    def test_get_predictor_demo(self, settings):
        settings.ML_DEMO_MODE = True
        assert isinstance(get_predictor(), DemoPredictor)

    def test_get_predictor_without_model_raises(self, settings, tmp_path):
        settings.ML_DEMO_MODE = False
        settings.ML_MODEL_PATH = tmp_path / "no.h5"
        with pytest.raises(model_loader.ModelUnavailable):
            get_predictor()

    def test_analyze_uses_configured_predictor(self, png_bytes, settings):
        settings.ML_DEMO_MODE = True
        prediction = analyze(read_image_bytes(png_bytes))
        assert prediction.mode == "demo"

    def test_analyze_path(self, tmp_path, png_bytes):
        path = tmp_path / "imagen.png"
        path.write_bytes(png_bytes)
        prediction, loaded = analyze_path(path)
        assert prediction.mode == "demo"
        assert loaded.array.shape[2] == 3

    def test_tensorflow_predictor_version_without_weights(self, tmp_path):
        predictor = TensorFlowPredictor(model_path=tmp_path / "no.h5")
        assert predictor.version == "sin-pesos"

    def test_tensorflow_predictor_mode(self):
        assert TensorFlowPredictor.mode == "model"


class TestPresentation:
    def test_mode_label_demo(self):
        assert mode_label("demo") == "Demostración"

    def test_mode_label_model(self):
        assert mode_label("model") == "Modelo entrenado"

    def test_mode_label_empty(self):
        assert mode_label("") == "Sin procesar"

    def test_explanation_label_demo(self):
        assert "referencia" in explanation_label("demo")

    def test_explanation_label_model(self):
        assert explanation_label("model") == "Grad-CAM"

    def test_build_presentation_demo(self):
        presentation = build_presentation(
            prediction="bacterial",
            probability=0.423,
            predictor_mode="demo",
            model_version="demo-0.1",
        )
        assert presentation["label"] == "Neumonía bacteriana"
        assert presentation["probability"] == "42.3%"
        assert presentation["is_demo"] is True
        assert "demostración" in presentation["warning"]

    def test_build_presentation_without_probability(self):
        presentation = build_presentation(
            prediction="",
            probability=None,
            predictor_mode="",
            model_version="",
        )
        assert presentation["label"] == "Sin resultado"
        assert presentation["probability"] == "—"

    def test_from_study_uses_attributes(self, study):
        presentation = from_study(study)
        assert presentation["mode"] == "Demostración"
        assert presentation["model_version"] == study.model_version
