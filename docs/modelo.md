# Modelo de inferencia

## Estado actual

| Elemento | Estado |
|---|---|
| Pesos `.h5` | **No incluidos en el repositorio** |
| Modo por defecto | `ML_DEMO_MODE=True` (heurística docente) |
| Grad-CAM real | Disponible cuando existen pesos y TensorFlow |
| Capa objetivo | `conv10_thisone` |
| Orden de clases | `0` bacteriana, `1` normal, `2` viral |

El repositorio original y las diapositivas del curso mencionan dos nombres distintos:
`WilhemNet86.h5` y `conv_MLP_84.h5`. **No se debe asumir que son equivalentes.** Antes de
activar el modelo hay que identificar el artefacto autorizado, su hash y el orden de clases.

## Arquitectura descrita por el proyecto original

Red convolucional basada en el trabajo de Pasa et al. para tamizaje de tuberculosis:

- 5 bloques convolucionales con conexiones *skip*.
- 16, 32, 48, 64 y 80 filtros de 3 × 3.
- Max pooling después de cada bloque y average pooling al final.
- Tres capas densas de 1024, 1024 y 3 neuronas.
- Dropout del 20 % en los bloques 4, 5 y después de la primera capa densa.
- Entrada: 512 × 512 en escala de grises.
- Salida: tres clases.

## Cómo activar el modelo real

1. Obtén el archivo por el canal autorizado del curso. No lo subas a Git.
2. Guárdalo fuera del repositorio o en `artifacts/model/` (ignorado por Git).
3. Verifica el orden de clases con una imagen de control y la documentación del entrenamiento.
4. Instala el extra de inferencia:

   ```bash
   uv sync --extra ml
   ```

5. Configura el entorno:

   ```bash
   ML_DEMO_MODE=False
   ML_MODEL_PATH=/ruta/absoluta/al/modelo.h5
   ```

6. Comprueba la carga y una inferencia de humo:

   ```bash
   uv run python manage.py shell -c "
   from src.ml.load_model import load_model, model_version
   from src.ml.integrator import analyze
   from src.ml.read_img import read_image
   m = load_model()
   print('capas:', len(m.layers))
   print('version:', model_version())
   img = read_image('ruta/a/una/radiografia.png')
   p = analyze(img.array)
   print(p.label, p.probability, p.mode, p.model_version)
   "
   ```

7. Carga un estudio desde la interfaz y confirma que el PDF diga “Modelo entrenado” y que el
   mapa se etiquete como Grad-CAM.

## Contrato de preprocesamiento

```python
batch = preprocess_image(array)
# (1, 512, 512, 1) float32, valores en [0, 1]
```

Pasos: `resize` a 512 × 512, conversión a gris, CLAHE (`clipLimit=2.0`, `tileGridSize=(4, 4)`),
normalización y expansión de dimensiones.

## Grad-CAM

`make_gradcam_heatmap` construye un modelo auxiliar con la salida de `conv10_thisone` y la
predicción. Calcula el gradiente de la clase ganadora respecto a los mapas de activación,
promedia los gradientes y pondera los canales. Luego `overlay_heatmap` superpone el mapa al
estudio original.

Si la capa no existe o TensorFlow no está disponible, el sistema muestra un mapa de
referencia y registra la advertencia; **no afirma que sea Grad-CAM**.

## Model Card mínima (completar al validar)

| Campo | Valor |
|---|---|
| Nombre y versión | Pendiente |
| Fuente de datos | Pendiente |
| Tamaño y composición | Pendiente |
| Métricas globales | Pendiente |
| Métricas por subgrupo | Pendiente |
| Sesgos conocidos | Pendiente |
| Uso previsto | Apoyo educativo, no diagnóstico |
| Fuera de uso | Decisiones clínicas autónomas |
| Responsable | Docente y equipo del curso |
| Fecha y hash | Pendiente |

## Ética y seguridad

- No uses imágenes de pacientes reales sin consentimiento y aprobación ética.
- No publiques pesos o datos en el repositorio.
- No presentes la probabilidad como diagnóstico.
- Documenta cualquier cambio de modelo y vuelve a ejecutar la suite.
- Si el modelo cambia, actualiza `model_version` y la bitácora lo reflejará automáticamente.
