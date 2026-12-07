from __future__ import annotations

import numpy as np

try:  # pragma: no cover
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None  # type: ignore[assignment]

DEFAULT_LAYER = "conv10_thisone"
DEFAULT_ALPHA = 0.5


class GradCAMError(RuntimeError):
    """El modelo no expone la capa convolucional esperada."""


def normalize_heatmap(heatmap: np.ndarray) -> np.ndarray:
    """Lleva un mapa de activaciones a ``[0, 1]`` de forma segura."""
    data = np.asarray(heatmap, dtype=np.float32)
    data = np.maximum(data, 0.0)
    maximum = float(np.max(data)) if data.size else 0.0
    if maximum <= 0:
        return np.zeros(data.shape, dtype=np.float32)
    return data / maximum


def saliency_heatmap(original_rgb: np.ndarray, size: int = 512) -> np.ndarray:
    """Mapa de referencia para el modo demostración.

    No es Grad-CAM: usa la magnitud del gradiente de la imagen para señalar
    bordes y estructuras de alto contraste. La interfaz y el PDF lo etiquetan
    como referencia, nunca como explicación del modelo.
    """
    cv = _require_cv2()
    gray = cv.cvtColor(np.asarray(original_rgb, dtype=np.uint8), cv.COLOR_RGB2GRAY)
    gray = cv.resize(gray, (size, size), interpolation=cv.INTER_AREA)
    blurred = cv.GaussianBlur(gray, (5, 5), 0)
    gx = cv.Sobel(blurred, cv.CV_32F, 1, 0, ksize=3)
    gy = cv.Sobel(blurred, cv.CV_32F, 0, 1, ksize=3)
    magnitude = cv.magnitude(gx, gy)
    magnitude = cv.GaussianBlur(magnitude, (9, 9), 0)
    normalized = normalize_heatmap(magnitude)
    reference = float(np.percentile(normalized, 95)) if normalized.size else 0.0
    if reference > 0:
        normalized = np.clip(normalized / reference, 0.0, 1.0)
    return np.power(normalized, 0.7).astype(np.float32)


def apply_colormap(heatmap: np.ndarray, size: int = 512) -> np.ndarray:
    cv = _require_cv2()
    resized = cv.resize(np.asarray(heatmap, dtype=np.float32), (size, size))
    uint8 = np.uint8(255 * normalize_heatmap(resized))
    colored = cv.applyColorMap(uint8, cv.COLORMAP_JET)
    return cv.cvtColor(colored, cv.COLOR_BGR2RGB)


def overlay_heatmap(
    original_rgb: np.ndarray,
    heatmap: np.ndarray,
    alpha: float = DEFAULT_ALPHA,
    size: int = 512,
) -> np.ndarray:
    """Superpone el mapa de calor sobre la radiografía original."""
    if not 0.0 <= alpha <= 1.0:
        raise GradCAMError("alpha debe estar entre 0 y 1.")
    cv = _require_cv2()
    base = cv.resize(np.asarray(original_rgb, dtype=np.uint8), (size, size))
    colored = apply_colormap(heatmap, size=size).astype(np.float32)
    blended = cv.addWeighted(base.astype(np.float32), 1.0 - alpha, colored, alpha, 0)
    return np.clip(blended, 0, 255).astype(np.uint8)


def _require_cv2():
    if cv2 is None:  # pragma: no cover
        raise GradCAMError("OpenCV no está instalado; ejecuta `uv sync`.")
    return cv2


def make_gradcam_heatmap(batch: np.ndarray, model, layer_name: str = DEFAULT_LAYER):
    """Grad-CAM real sobre la última capa convolucional del modelo."""
    try:
        import tensorflow as tf
    except ImportError as exc:  # pragma: no cover - opcional
        raise GradCAMError("TensorFlow no está disponible para calcular Grad-CAM.") from exc

    try:
        target_layer = model.get_layer(layer_name)
    except (ValueError, AttributeError) as exc:
        raise GradCAMError(
            f"El modelo no tiene la capa '{layer_name}'. Revisa el artefacto .h5."
        ) from exc

    gradient_model = tf.keras.models.Model(
        inputs=model.inputs[0], outputs=[target_layer.output, model.outputs[0]]
    )
    with tf.GradientTape() as tape:
        outputs = gradient_model(batch)
        if isinstance(outputs, (list, tuple)):
            conv_output, predictions = outputs[0], outputs[1]
        else:  # pragma: no cover - backend con salida única
            conv_output, predictions = outputs, model(batch)
        if isinstance(predictions, (list, tuple)):
            predictions = predictions[0]
        class_index = tf.argmax(predictions[0])
        class_channel = predictions[:, class_index]

    grads = tape.gradient(class_channel, conv_output)
    if grads is None:
        raise GradCAMError("No fue posible calcular gradientes para Grad-CAM.")
    pooled = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv = conv_output[0]
    heatmap = tf.reduce_sum(conv * pooled, axis=-1)
    heatmap = tf.maximum(heatmap, 0)
    maximum = tf.reduce_max(heatmap)
    heatmap = tf.math.divide_no_nan(heatmap, maximum)
    return heatmap.numpy()
