# Modelo de inferencia

## Estado actual

| Elemento | Estado |
|---|---|
| Pesos `.h5` | **No versionados**. En el entorno local de desarrollo están en `artifacts/model/conv_MLP_84.h5` (112.4 MB, SHA-256 `d9548ff6fd2c…`). |
| Modo por defecto del repositorio | `ML_DEMO_MODE=True` en `.env.example` (una copia nueva sin pesos funciona en demo). |
| Modo del entorno local | `ML_DEMO_MODE=False`, con TensorFlow 2.22 y el modelo real cargado. |
| Grad-CAM real | Verificado sobre `conv10_thisone`. |
| Capa objetivo | `conv10_thisone` |
| Orden de clases | `0` bacteriana, `1` normal, `2` viral |

El repositorio original y las diapositivas del curso mencionan dos nombres distintos:
`WilhemNet86.h5` y `conv_MLP_84.h5`. El artefacto usado y verificado es
**`conv_MLP_84.h5`**. No se debe asumir que ambos archivos son equivalentes.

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
2. Guárdalo en `artifacts/model/conv_MLP_84.h5` (ignorado por Git).
3. Verifica el orden de clases con una imagen de control y la documentación del entrenamiento.
4. Instala el extra de inferencia:

   ```bash
   make install-ml
   ```

5. Configura el entorno (`.env`):

   ```bash
   ML_DEMO_MODE=False
   # Opcional si usas otra ruta:
   # ML_MODEL_PATH=/ruta/absoluta/al/conv_MLP_84.h5
   ```

6. Comprueba la carga, las capas y una inferencia de humo:

   ```bash
   make model-status
   uv run python manage.py model_status --predict ruta/a/una/radiografia.png
   ```

7. Carga un estudio desde la interfaz y confirma que el PDF diga “Modelo entrenado” y que el
   mapa se etiquete como Grad-CAM.

## Verificación técnica realizada

| Prueba | Resultado |
|---|---|
| Carga del `.h5` | Correcta con TensorFlow 2.22 y Keras 3.16 |
| Entrada / salida | `(None, 512, 512, 1)` / `(None, 3)` |
| Capas | 57; `conv10_thisone` presente |
| Predicción DICOM | Clase viral, probabilidad > 95 % |
| Predicción JPEG | Clase bacteriana, probabilidad > 88 % |
| Grad-CAM | Generado y superpuesto correctamente |
| Tiempo de inferencia | Menos de 1 s tras cargar el modelo (CPU) |

Estas cifras son una **prueba de humo técnica**, no una validación clínica. No demuestran
sensibilidad, especificidad ni seguridad. En una de las pruebas el Grad-CAM concentró
activación en bordes y material externo (electrodos), lo que refuerza la necesidad de auditar
sesgos y artefactos antes de cualquier uso real.

> Las radiografías usadas para la prueba no se versionan ni se incluyen en capturas públicas.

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
| Nombre y versión | `conv_MLP_84` · `h5-d9548ff6fd2c` |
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
