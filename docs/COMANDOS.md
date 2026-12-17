# Comandos y referencia operativa — UAO Neumonía

Este documento concentra los targets del Makefile, los scripts del repositorio, los extras de
dependencias, las variables de entorno y las rutas publicadas. `make commands` verifica que esta
referencia siga sincronizada con el código y `make audit` revisa estructura, pruebas e informe.

## 1. Preparación del entorno

```bash
createdb uao_neumonia
cp .env.example .env
make install
make migrate
make seed
make run
```

- `make install`: `uv sync` con las dependencias base.
- `make install-ml`: `uv sync --extra ml`; instala TensorFlow para usar el modelo real.
- `make dev`: `make install` y `make pre-commit-install`.
- `make pre-commit-install`: registra los hooks de pre-commit en el clon local.
- `make db-create`: crea la base local `uao_neumonia` si no existe.
- `make migrate`: aplica migraciones de Django.
- `make makemigrations`: genera migraciones nuevas.
- `make seed`: carga datos sintéticos idempotentes con `seed_demo`.
- `make run`: levanta el servidor de desarrollo en `127.0.0.1:8765`.
- `make superuser`: crea un superusuario de Django.

## 2. Calidad, pruebas y seguridad

- `make help`: lista los targets disponibles.
- `make lint`: `uv run ruff check .`.
- `make format`: formatea con Ruff.
- `make format-check`: verifica formato sin modificar archivos.
- `make typecheck`: `uv run ty check src`.
- `make test`: ejecuta pytest.
- `make test-cov`: pytest con cobertura de `src`.
- `make check`: lint, formato, tipos y pruebas.
- `make pre-commit`: ejecuta todos los hooks de pre-commit sobre el repositorio.
- `make deploy-check`: valida la configuración de producción con `manage.py check --deploy`;
  reporta el aviso esperado `security.W021` por no activar `SECURE_HSTS_PRELOAD`.
- `make scan-skill`: audita `.opencode/skills/radiografia-segura/` con SkillSpector y `--no-llm`.
- `make email-test TO=correo@ejemplo.com`: envía un correo de prueba con la configuración actual.
- `make model-status`: verifica el artefacto `.h5`, sus capas y clases.
- `make pr-merge PR=123`: squash and merge del PR y borrado de la rama con GitHub CLI.
- `make clean`: elimina cachés y artefactos locales.

## 3. Docker y despliegue

- `make docker-build`: construye la imagen `uao-neumonia` con el `Dockerfile`.
- `make docker-up`: levanta la aplicación y PostgreSQL con Docker Compose en el puerto 8765.
- `make docker-down`: detiene los contenedores.
- `scripts/start.sh`: aplica migraciones, ejecuta `collectstatic` y arranca Gunicorn en Railway o
  Docker usando `PORT` y `WEB_CONCURRENCY`.

## 4. Informe final y documentación

- `make informe-cover`: ejecuta `scripts/build_informe_cover.py` y genera la portada institucional
  `docs/figures/informe/cover_informe.jpg` a partir de `docs/figures/informe/uao_banner.jpg`.
- `make informe-figures`: ejecuta `scripts/build_informe_figures.py` y genera los cuatro diagramas
  del informe en `docs/figures/informe/`.
- `make informe`: encadena portada, diagramas y `scripts/build_informe_docx.py`; produce
  `docs/INFORME_FINAL_UAO_NEUMONIA.docx` desde `docs/INFORME_FINAL_UAO_NEUMONIA.md`.
- `make commands`: ejecuta `scripts/check_commands_doc.py` y verifica esta referencia.
- `make audit`: ejecuta `make check`, `make commands` y `scripts/audit_repo.py` (estructura, pruebas,
  DOCX, tamaño, imágenes y Markdown sin procesar).

## 5. Extras y dependencias

- `--extra ml`: instala TensorFlow y Keras para el predictor real y Grad-CAM (`make install-ml`).
- Dependencias de desarrollo: pytest, pytest-django, pytest-cov, Ruff, ty, pre-commit, pypdf y
  python-docx (este último solo para generar y auditar el informe Word).

## 6. Variables de entorno

| Variable | Uso |
|---|---|
| `DJANGO_SECRET_KEY` | Clave de firma de Django; obligatoria y secreta en producción |
| `DJANGO_DEBUG` | `True` en desarrollo, `False` en producción |
| `DJANGO_ALLOWED_HOSTS` | Hosts permitidos, separados por coma |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Orígenes confiables para CSRF |
| `DATABASE_URL` | Cadena de conexión a PostgreSQL |
| `ML_DEMO_MODE` | `True` usa DemoPredictor; `False` usa el modelo real |
| `ML_MODEL_PATH` | Ruta al artefacto `.h5` |
| `ML_MAX_UPLOAD_BYTES` | Tamaño máximo de subida; por defecto 15728640 |
| `DJANGO_EMAIL_BACKEND` | Backend de correo; consola en desarrollo, SMTP en producción |
| `EMAIL_HOST` | Servidor SMTP |
| `EMAIL_PORT` | Puerto SMTP |
| `EMAIL_USE_TLS` | Activa TLS en SMTP |
| `EMAIL_HOST_USER` | Usuario SMTP |
| `EMAIL_HOST_PASSWORD` | Contraseña SMTP; secreta |
| `DEFAULT_FROM_EMAIL` | Remitente de los correos |
| `LOG_LEVEL` | Nivel de logging (INFO por defecto) |

Variables adicionales usadas en producción: `DJANGO_MEDIA_ROOT`, `DJANGO_SECURE_COOKIES`,
`DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_SECURE_HSTS_SECONDS` y `WEB_CONCURRENCY`.

## 7. Rutas publicadas

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | Portada pública |
| GET | `/panel/` | Panel del profesional |
| GET | `/como-funciona/` | Explicación del flujo y los módulos |
| GET | `/para-pacientes/` | Información para pacientes |
| GET | `/privacidad/` | Privacidad y tratamiento de datos |
| GET | `/salud/` | Health check JSON |
| GET, POST | `/cuenta/entrar/` | Inicio de sesión |
| POST | `/cuenta/salir/` | Cierre de sesión |
| GET, POST | `/cuenta/perfil/` | Perfil de la cuenta |
| GET, POST | `/cuenta/clave/` | Cambio de contraseña |
| GET | `/pacientes/` | Listado y búsqueda de pacientes |
| GET, POST | `/pacientes/nuevo/` | Registro de paciente |
| GET | `/pacientes/mi-historial/` | Historial del paciente |
| GET | `/pacientes/mis-datos/` | Datos personales del paciente |
| GET | `/pacientes/<cedula>/` | Expediente del paciente |
| GET, POST | `/pacientes/<cedula>/editar/` | Edición de paciente |
| POST | `/pacientes/<cedula>/acceso/` | Crear acceso al portal |
| GET, POST | `/estudios/nuevo/` | Carga de estudio |
| GET | `/estudios/<uuid>/` | Detalle de estudio |
| POST | `/estudios/<uuid>/publicar/` | Publicar estudio |
| GET | `/estudios/<uuid>/imagen/` | Imagen original privada |
| GET | `/estudios/<uuid>/mapa/` | Mapa de calor privado |
| GET | `/informes/` | Listado de informes |
| POST | `/informes/<uuid>/generar/` | Generar nueva versión del PDF |
| GET | `/informes/<uuid>/<version>/` | Descargar PDF como `<cedula>.pdf` |
| GET, POST | `/informes/<uuid>/<version>/correo/` | Enviar informe por correo |
| GET, POST | `/admin/` | Django Admin |

## 8. Scripts del repositorio

- `scripts/start.sh`: arranque de producción (migraciones, estáticos y Gunicorn).
- `scripts/build_informe_cover.py`: portada institucional UAO en JPEG.
- `scripts/build_informe_figures.py`: diagramas de arquitectura, flujo, modelo de datos y CI/CD.
- `scripts/build_informe_docx.py`: genera el DOCX con estilos, tablas, figuras y TOC automático.
- `scripts/check_commands_doc.py`: comprueba que este documento cubra targets, scripts, extras,
  variables y endpoints.
- `scripts/audit_repo.py`: auditoría no destructiva de archivos, pruebas y DOCX.
