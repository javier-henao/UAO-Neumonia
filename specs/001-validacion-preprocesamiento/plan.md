# Plan técnico — Validación del preprocesamiento

## Enfoque

1. **Rojo:** agregar pruebas que describan el contrato y confirmar que fallan.
2. **Verde:** implementar `_validate_array` y usarla en `preprocess_image` y `resize`.
3. **Refactor:** cerrar archivos en PDF/correo, actualizar la fixture DICOM y activar
   `pytest -W error` para que un warning ignored no se convierta en un fallo futuro.

## Archivos

| Archivo | Cambio |
|---|---|
| `src/ml/preprocess_img.py` | Validación de arreglos vacíos, no numéricos, NaN e infinitos |
| `src/studies/services.py` | Captura `PreprocessError` y deja el estudio en borrador |
| `src/reports/services.py` | Cierra el PDF antes de adjuntarlo al correo |
| `src/reports/views.py` | Descarga el PDF desde memoria, sin dejar el archivo abierto |
| `src/studies/views.py` | Sirve imágenes desde memoria, sin dejar el archivo abierto |
| `src/reports/pdf.py` | Cierra la imagen PIL al generar el PNG del informe |
| `src/config/settings_test.py` | Retira WhiteNoise de las pruebas |
| `tests/conftest.py` | Usa `enforce_file_format=True` de pydicom |
| `pyproject.toml` | `filterwarnings = ["error"]` |
| `tests/test_ml.py` | Cuatro pruebas nuevas de preprocesamiento |
| `tests/test_studies.py` | Prueba de integración del error en el servicio |

## Riesgos

- **Cambio de comportamiento:** una imagen válida no debe fallar. Se cubre con AC-4 y con toda
  la suite existente.
- **Memoria al servir archivos:** leer PDF/imágenes en memoria es aceptable para los límites
  actuales (15 MB de subida) y evita descriptores abiertos.
- **Warnings de terceros:** si una dependencia emite un warning no controlado, se documenta y
  se aísla con una regla específica; no se silencia globalmente.

## Reversión

Revertir el commit de la rama. La validación es aditiva; no cambia migraciones ni datos.
