---
name: Radiografía segura
description: Valida y procesa radiografías DICOM, JPEG y PNG en UAO Neumonía sin NaN, infinitos, archivos vacíos ni datos reales; úsala antes de modificar el pipeline o interpretar un estudio.
---

# Radiografía segura

## Cuándo usarla

- Antes de modificar `src/ml/read_img.py`, `src/ml/preprocess_img.py` o el integrador.
- Cuando llegue una imagen nueva y haya que verificar que el pipeline la acepta.
- Cuando un estudio quede en borrador por un error de imagen.
- Antes de generar un PDF o enviar un correo con datos de un paciente.

## Reglas

1. No uses radiografías reales en pruebas, capturas, commits ni documentación.
2. No inventes resultados clínicos ni presentes el modo demostración como diagnóstico.
3. No reduzcas la suite de pruebas existente; agrega casos de regresión.
4. No subas el `.h5`, `.env`, medios de pacientes ni credenciales.
5. Un error de imagen debe ser explícito; nunca debe llegar un tensor con `NaN` al modelo.

## Flujo

1. Lee el archivo con `src.ml.read_img.read_image`. Acepta DICOM, JPEG y PNG.
2. Verifica que el arreglo no esté vacío, sea 2D o 3D y contenga valores numéricos finitos.
3. Ejecuta `preprocess_image`: debe devolver `(1, 512, 512, 1)` `float32` en `[0, 1]`.
4. Si hay `NaN`, infinitos o un arreglo vacío, espera `PreprocessError` con un mensaje claro.
5. Si el error ocurre al crear un estudio, confirma que queda en `draft`, con la nota y sin
   predicción.
6. Para un estudio válido, revisa que la respuesta incluya el modo (`demo` o `model`) y que el
   PDF no afirme más de lo que el modelo puede sostener.

## Verificación

```bash
uv run pytest tests/test_ml.py -q
make check
```

La suite debe quedar en verde, sin warnings y sin eliminar casos existentes.

## Señales de alerta

- `cv2.error: !ssize.empty()`: falta validar dimensiones antes de OpenCV.
- Un tensor con `NaN`: la entrada no era finita; detén la inferencia.
- Un estudio con `prediction` pero `notes` de error: revisa el orden de guardado.
- Un PDF que diga “diagnóstico” sin revisión profesional: corrige el texto y el flujo.
