# Código legado

`detector_neumonia.py` se conserva solo como referencia histórica del proyecto original
(`dalquinones/UAO-Neumonia`). **No se ejecuta ni forma parte de la aplicación.**

## Fallos conocidos del original

1. Usa `tf` sin importarlo y llama a `model_fun()` sin definirla: el arranque falla.
2. Ofrece JPEG en el selector, pero envía todos los archivos a `read_dicom_file`.
3. `read_jpg_file` existe, pero nunca se usa.
4. Depende de `tkcap` y de una captura de pantalla para producir el PDF.
5. Guarda un CSV con cédula, clase y probabilidad, sin versión de modelo ni auditoría.
6. No tiene pruebas, entorno reproducible ni separación de responsabilidades.
7. Usa `pip` y `requirements.txt`, prohibidos por el estándar del curso.

La versión web corrige estos puntos en `src/ml/` y `src/studies/`, y documenta el cambio en
`CONSTITUTION.md`.
