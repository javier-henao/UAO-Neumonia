# TDD — Validación del preprocesamiento

**Fecha:** 2026-12-07
**Rama:** `feat/validacion-preprocesamiento`
**Spec:** [`specs/001-validacion-preprocesamiento/spec.md`](../../specs/001-validacion-preprocesamiento/spec.md)

## 1. Línea base

Antes de tocar código:

```text
289 tests collected
```

La suite existente se conserva completa. Las pruebas nuevas se suman; no se elimina ni se
marca `xfail` ninguna existente.

## 2. Rojo

Se agregaron cuatro pruebas en `tests/test_ml.py`:

```bash
uv run pytest tests/test_ml.py -q \
  -k "nan or infinite or empty_array or output_is_finite"
```

Resultado:

```text
FAILED test_rejects_nan - DID NOT RAISE PreprocessError
FAILED test_rejects_infinite - DID NOT RAISE PreprocessError
FAILED test_rejects_empty_array - cv2.error: !ssize.empty()
3 failed, 1 passed
```

La prueba de salida finita ya pasaba porque el PNG de prueba es válido. Las tres fallas
demuestran el problema: `NaN`/`inf` se colaban y el arreglo vacío llegaba a OpenCV.

## 3. Verde

Se implementó `_validate_array` y se usó en `preprocess_image` y `resize`. La misma selección
pasó:

```text
5 passed
```

## 4. Refactor y limpieza de warnings

- `create_study` captura `PreprocessError` y deja el estudio en borrador con la nota.
- Se cierran los archivos de PDF, imágenes y adjuntos con context managers.
- La fixture DICOM usa `enforce_file_format=True` (pydicom 3).
- Se retiró WhiteNoise del middleware de pruebas.
- `pyproject.toml` activa `filterwarnings = ["error"]`.

## 5. Verificación final

```bash
make check
```

```text
All checks passed!
294 passed in 18.76s
```

Las 289 pruebas originales siguen presentes; las 5 nuevas cubren la regresión y la integración
con el servicio. No hay warnings de pytest.
