# Especificación 001 — Validación del preprocesamiento

| Campo | Valor |
|---|---|
| Estado | Implementada |
| Fecha | 2026-12-07 |
| Autores | Javier Henao, con revisión de Daniela Olave y Jorge Gutiérrez |
| Rama | `feat/validacion-preprocesamiento` |
| Módulo | `src/ml/preprocess_img.py` |

## Contexto

El pipeline recibe radiografías DICOM, JPEG o PNG y debe entregar al modelo un tensor
`(1, 512, 512, 1)` `float32`, finito y en `[0, 1]`. En la revisión se comprobó que una imagen
con `NaN` o infinitos producía un tensor aparentemente válido y que un arreglo vacío dejaba
escapar un `cv2.error`. Ambos casos son errores silenciosos: el modelo podría predecir sobre
datos corruptos o la vista mostrar un error técnico poco claro.

## Objetivo

Rechazar entradas inválidas **antes** de tocar OpenCV o el modelo, con un error de dominio
claro, preservando el comportamiento de las imágenes válidas y sin reducir la suite existente.

## Requisitos funcionales

- **RF-1.** Validar que el arreglo no esté vacío, sea 2D o 3D con canales y contenga valores
  numéricos finitos.
- **RF-2.** Elevar `PreprocessError` con un mensaje que explique el problema; nunca dejar
  escapar `cv2.error` por una entrada vacía.
- **RF-3.** Mantener el contrato de salida para entradas válidas: forma `(1, 512, 512, 1)`,
  `float32`, finito y en `[0, 1]`.
- **RF-4.** Si `create_study` recibe un error de preprocesamiento, conservar el estudio en
  estado borrador, registrar el motivo en `notes` y no guardar una predicción.
- **RF-5.** No agregar dependencias nuevas y conservar los 289 casos de prueba previos.

## Criterios de aceptación

| ID | Dado | Cuando | Entonces |
|---|---|---|---|
| AC-1 | Una imagen 2D con `NaN` | Se preprocesa | Se eleva `PreprocessError` que menciona valores no finitos |
| AC-2 | Una imagen 2D con `inf` | Se preprocesa | Se eleva `PreprocessError` que menciona valores no finitos |
| AC-3 | Un arreglo vacío | Se preprocesa | Se eleva `PreprocessError`, no `cv2.error` |
| AC-4 | Una imagen PNG/JPEG/DICOM válida | Se preprocesa | Tensor `(1, 512, 512, 1)`, `float32`, finito, en `[0, 1]` |
| AC-5 | Un error de preprocesamiento | Se crea un estudio | Estado `draft`, `prediction` vacía y `notes` con el motivo |
| AC-6 | La suite completa | Se ejecuta `make check` | 294 pruebas en verde y sin warnings |

## Fuera de alcance

- Precisión clínica del modelo.
- Validación de que la imagen sea realmente una radiografía de tórax.
- Nuevos formatos de imagen.

## Evidencia

- `tests/test_ml.py::TestPreprocess::test_rejects_nan`
- `tests/test_ml.py::TestPreprocess::test_rejects_infinite`
- `tests/test_ml.py::TestPreprocess::test_rejects_empty_array`
- `tests/test_ml.py::TestPreprocess::test_output_is_finite`
- `tests/test_studies.py::TestStudyServices::test_create_study_handles_preprocess_error`
- Bitácora TDD: [`docs/tdd/2026-12-07-validacion-preprocesamiento.md`](../../docs/tdd/2026-12-07-validacion-preprocesamiento.md)
