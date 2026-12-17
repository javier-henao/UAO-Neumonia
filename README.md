# UAO Neumonía

Plataforma web educativa para el apoyo a la lectura de radiografías de tórax. Convierte el
detector de neumonía de escritorio en un expediente multiusuario con panel profesional,
portal del paciente, informes PDF versionados y trazabilidad auditable.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Pruebas](<https://img.shields.io/badge/pruebas-294%20pytest-0B4F4A>)
![Licencia](https://img.shields.io/badge/licencia-MIT-2E7D32)

> **Aviso educativo.** Este proyecto no es un dispositivo médico, no emite diagnósticos y no
> reemplaza la lectura de un profesional. No debe usarse con pacientes reales sin validación
> clínica, comité de ética y las certificaciones sanitarias correspondientes.

![Portada en modo claro](docs/capturas/portada-claro.png)

## Tabla de contenidos

1. [Qué resuelve](#qué-resuelve)
2. [Funcionalidades por rol](#funcionalidades-por-rol)
3. [Stack](#stack)
4. [Inicio rápido](#inicio-rápido)
5. [Credenciales de demostración](#credenciales-de-demostración)
6. [Arquitectura](#arquitectura)
7. [Pipeline de imágenes](#pipeline-de-imágenes)
8. [Informe PDF, correo y trazabilidad](#informe-pdf-correo-y-trazabilidad)
9. [Pruebas y calidad](#pruebas-y-calidad)
10. [Modo demostración y modelo real](#modo-demostración-y-modelo-real)
11. [Despliegue en Railway](#despliegue-en-railway)
12. [Estructura del repositorio](#estructura-del-repositorio)
13. [CRISP-DM y ASUM-DM](#crisp-dm-y-asum-dm)
14. [Privacidad y límites](#privacidad-y-límites)
15. [Contribución](#contribución)
16. [Manual del equipo](#manual-del-equipo)
17. [Licencia y créditos](#licencia-y-créditos)

> **Antes de tocar código, lee [MANUAL_EQUIPO.md](MANUAL_EQUIPO.md).** Es el documento vivo
> para Daniela, Jorge y Javier: comandos, arquitectura, modelo, PRs, Railway y reglas de
> actualización.

## Qué resuelve

El repositorio original (`dalquinones/UAO-Neumonia`) abre una ventana de Tkinter, guarda un CSV
y produce un PDF capturando la pantalla. No tiene pruebas, entorno reproducible ni forma de
distinguir usuarios. Esta versión conserva el flujo clínico del curso y lo lleva a web:

- el profesional registra al paciente, carga la radiografía, revisa el resultado y publica;
- el paciente entra con su cédula, ve solo sus estudios publicados y descarga su informe;
- cada acción queda en una bitácora con responsable, fecha, versión del modelo y huella del
  archivo;
- el PDF se titula con la cédula y se puede reimprimir sin borrar versiones anteriores.

| Panel profesional                             | Estudio con Grad-CAM                  |
| --------------------------------------------- | ------------------------------------- |
| ![Panel](docs/capturas/panel-profesional.png) | ![Estudio](docs/capturas/estudio.png) |

| Portal del paciente                          | Modo oscuro                                         |
| -------------------------------------------- | --------------------------------------------------- |
| ![Portal](docs/capturas/portal-paciente.png) | ![Portada oscura](docs/capturas/portada-oscuro.png) |

## Funcionalidades por rol

### Profesional de salud

- Registro de pacientes con cédula única, fecha de nacimiento, contacto y consentimientos.
- Búsqueda por cédula o nombre y expediente con todos los estudios.
- Carga de DICOM, JPEG o PNG con validación de formato y tamaño.
- Inferencia con probabilidad y mapa de calor.
- Revisión obligatoria: impresión diagnóstica y recomendaciones antes de publicar.
- Generación de PDF, reimpresión versionada y envío por correo autorizado.
- Bitácora por estudio y panel con actividad reciente.

### Paciente

- Acceso con usuario o correo; la cuenta la crea el personal de salud.
- Historial de estudios publicados, ordenado por fecha.
- Radiografía, mapa de calor, impresión y recomendaciones.
- Descarga del informe PDF.
- Datos personales y estado de sus consentimientos.

### Administración

- Django Admin para usuarios, pacientes, estudios, informes y envíos.
- Roles `doctor`, `patient` y `admin`; los permisos se validan en cada vista y descarga.

## Stack

| Capa          | Tecnología                                                                       |
| ------------- | --------------------------------------------------------------------------------- |
| Lenguaje      | Python 3.13, `uv` y `uv.lock`                                                 |
| Web           | Django 5.2 LTS, plantillas server-side, WhiteNoise, Gunicorn                      |
| Base de datos | PostgreSQL 17 (`psycopg`)                                                       |
| Imágenes     | NumPy, OpenCV headless, pydicom, Pillow                                           |
| PDF           | ReportLab                                                                         |
| Inferencia    | TensorFlow 2.22 / Keras 3.16 como extra (`make install-ml`) para el modelo real |
| Calidad       | Ruff, `ty`, pytest, pytest-django, pre-commit, GitHub Actions                   |
| Despliegue    | Docker, Docker Compose y Railway                                                  |

## Inicio rápido

Requisitos: Python 3.13, [`uv`](https://docs.astral.sh/uv/), PostgreSQL 17 y `make`.

```bash
# 1. Clonar
git clone <URL_DEL_REPOSITORIO> UAO-Neumonia
cd UAO-Neumonia

# 2. Crear la base local
createdb uao_neumonia

# 3. Configurar variables
cp .env.example .env

# 4. Instalar dependencias (genera .venv)
make install

# 5. Migrar y cargar la demo
make migrate
make seed

# 6. Ejecutar
make run
```

Abre `http://127.0.0.1:8765/`.

**Criterio del curso:** una persona puede clonar, migrar y ejecutar en menos de cinco
minutos. `make install` es el único paso que descarga dependencias.

### Credenciales de demostración

`make seed` crea datos sintéticos, no una radiografía real:

| Rol         | Usuario               | Contraseña      |
| ----------- | --------------------- | ---------------- |
| Profesional | `medico@uao.edu.co` | `DemoUAO2026*` |
| Paciente    | `10000001`          | `DemoUAO2026*` |

Cambia estas claves antes de cualquier despliegue público.

#### Activar el modelo real

El artefacto `conv_MLP_84.h5` (112 MB) no se versiona. Si lo tienes:

```bash
mkdir -p artifacts/model
cp /ruta/autorizada/conv_MLP_84.h5 artifacts/model/
make install-ml            # instala TensorFlow como extra
# edita .env: ML_DEMO_MODE=False
make model-status          # verifica ruta, versión, capas y clases
```

Predicción de humo sobre una radiografía:

```bash
uv run python manage.py model_status --predict /ruta/radiografia.dcm
```

Sin pesos, la app sigue en modo demostración y lo indica en pantalla y en el PDF.

### Comandos útiles

```bash
make help          # lista todos los targets
make check         # lint + formato + tipos + pruebas
make test-cov      # pruebas con cobertura
make seed          # datos de demostración (idempotente)
make run           # servidor en 127.0.0.1:8765
make migrate       # aplica migraciones
make install-ml    # TensorFlow para el modelo real
make model-status  # diagnóstico del artefacto .h5
make scan-skill    # audita la skill con SkillSpector
make superuser     # crea un administrador
make deploy-check  # verifica configuración de producción
make informe       # regenera portada, diagramas y DOCX del informe final
make commands      # verifica que docs/COMANDOS.md esté sincronizado
make audit         # ejecuta check, commands y auditoría del informe
```

La referencia completa de comandos, scripts, extras, variables y endpoints está en
[`docs/COMANDOS.md`](docs/COMANDOS.md).

## Arquitectura

```text
Navegador
   │ HTTPS
   ▼
Django (Gunicorn)
   ├── accounts   → usuario, rol, cédula, autenticación por correo
   ├── patients   → paciente, consentimientos, portal
   ├── studies    → estudio, inferencia, eventos, archivos privados
   ├── reports    → PDF versionado, correo, entregas
   ├── core       → portada, panel, salud, middleware, comandos
   └── ml         → read_img · preprocess_img · load_model · grad_cam · integrator
        │
        ├── PostgreSQL (metadatos, versiones, auditoría)
        └── Almacenamiento privado (radiografías, mapas de calor, PDF)
```

### Modelo de datos

```text
User 1 ─── 0..1 Patient 1 ─── * Study 1 ─── * ClinicalReport 1 ─── * EmailDelivery
                                              │
                                              └── * StudyEvent (bitácora)
```

- `Patient.cedula` es única. `Patient.user` es opcional: un paciente puede existir sin portal.
- `Study` usa UUID público, guarda huella SHA-256, clase, probabilidad, versión del modelo,
  modo de inferencia, revisión y estado (`draft`, `processed`, `published`, `archived`).
- `ClinicalReport` versiona los PDF por estudio. Reimprimir crea `v2`, `v3`, etc.
- `StudyEvent` registra creación, inferencia, consulta, publicación, generación, descarga,
  reimpresión, correo y acceso denegado.

### Reglas de acceso

- El profesional ve todos los estudios.
- El paciente ve solo estudios publicados de su propia cédula.
- Las imágenes y los PDF se sirven por vistas autenticadas; `MEDIA_URL` no está expuesto en
  `urls.py`.
- Cada descarga, reimpresión o envío deja un evento.

## Pipeline de imágenes

Los seis módulos exigidos por el curso viven en `src/ml/`:

| Módulo               | Responsabilidad                                                    |
| --------------------- | ------------------------------------------------------------------ |
| `read_img.py`       | Leer DICOM, JPEG o PNG y normalizar a RGB uint8.                   |
| `preprocess_img.py` | Redimensionar a 512 × 512, gris, CLAHE y normalizar a `[0, 1]`. |
| `load_model.py`     | Cargar el `.h5` una sola vez, con caché y versión por hash.    |
| `grad_cam.py`       | Calcular Grad-CAM y superponer el mapa de calor.                   |
| `integrator.py`     | Orquestar preprocesar → predecir → explicar.                     |
| `ui.py`             | Adaptador web: formularios, permisos y presentación.              |

El contrato de salida del preprocesamiento es `(1, 512, 512, 1)` `float32` en `[0, 1]` y está
cubierto por pruebas.

## Informe PDF, correo y trazabilidad

- El PDF incluye paciente, cédula, edad, fecha, resultado, probabilidad, versión del modelo,
  radiografía, mapa de calor, impresión profesional, recomendaciones y aviso educativo.
- El archivo descargado se llama `<cedula>.pdf`; internamente cada versión usa
  `reports/<cedula>/<estudio>/informe-vN.pdf`.
- El correo adjunta el PDF solo si el paciente registró correo y autorizó el envío.
- Cada intento de envío queda en `EmailDelivery` con estado, error y fecha.
- La bitácora permite reconstruir qué ocurrió con cada estudio y quién lo hizo.

### Configurar correo real

El repositorio usa **consola** por defecto: el mensaje se imprime en el log y **no sale a
Internet**. La interfaz ahora marca ese intento como “simulado” y muestra un aviso; no afirma
que el correo llegó.

Para una entrega real, configura SMTP en `.env`:

```bash
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp-mail.outlook.com      # Outlook personal
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=javier.henao@outlook.com
EMAIL_HOST_PASSWORD=app-password-de-outlook
DEFAULT_FROM_EMAIL=UAO Neumonía <javier.henao@outlook.com>
```

- **Outlook:** usa una contraseña de aplicación, no la contraseña normal. La cuenta debe tener
  la autenticación SMTP habilitada.
- **Gmail:** `smtp.gmail.com`, puerto 587, TLS y contraseña de aplicación.
- **Servicios transaccionales:** Resend, Brevo o SendGrid entregan credenciales SMTP propias.
- Nunca subas `.env` ni la contraseña al repositorio.

Prueba sin pasar por la interfaz:

```bash
make email-test TO=javier.henao@outlook.com
```

Si el comando dice “aceptado por el servidor”, revisa también la carpeta de **spam**. Si falla,
el mensaje de error indica autenticación, TLS o conexión.

## Pruebas y calidad

```bash
make check
```

- **294 pruebas** con pytest y patrón AAA.
- Cobertura de modelos, formularios, servicios, pipeline de imágenes, PDF, correo,
  permisos, accesos, comandos y flujo clínico completo.
- Ruff para lint y formato; `ty` para tipos (con las reglas de Django documentadas en
  `CONSTITUTION.md`).
- CI en GitHub Actions con PostgreSQL de servicio.
- `pytest` corre con `filterwarnings = error`: un warning no ignorado rompe la suite.

### Spec, TDD y herramientas agénticas

- **Django 6.1.4 y correo:** el bump de Dependabot actualizó `uv.lock` a Django 6.1.4, que marca
  `EMAIL_*` como deprecado. `pytest` ignora solo ese aviso (`RemovedInDjango2028Warning`) y mantiene
  `error` para los demás; migrar la configuración a `MAILERS` antes de Django 2028 es deuda técnica.
- **Informe final:** [`docs/INFORME_FINAL_UAO_NEUMONIA.md`](docs/INFORME_FINAL_UAO_NEUMONIA.md) y
  `docs/INFORME_FINAL_UAO_NEUMONIA.docx`; se regeneran con `make informe`.
- **Spec:** [`specs/001-validacion-preprocesamiento/spec.md`](specs/001-validacion-preprocesamiento/spec.md),
  con criterios de aceptación verificables.
- **TDD:** evidencia rojo → verde → refactor en
  [`docs/tdd/2026-12-07-validacion-preprocesamiento.md`](docs/tdd/2026-12-07-validacion-preprocesamiento.md).
- **MCP Engram:** conectado en [`.opencode/opencode.json`](.opencode/opencode.json); la
  decisión está guardada como memoria `#1` del proyecto. Evidencia en
  [`docs/engram/2026-12-07-validacion-preprocesamiento.md`](docs/engram/2026-12-07-validacion-preprocesamiento.md).
- **Skill auditada:** `.opencode/skills/radiografia-segura/`, auditada con SkillSpector 2.13.9
  con resultado **SAFE**, 0 hallazgos. Reporte en
  [`docs/auditorias/skillspector-radiografia-segura.md`](docs/auditorias/skillspector-radiografia-segura.md).

```bash
make test
make test-cov
uv run pre-commit run --all-files
```

## Modo demostración y modelo real

El proyecto quedó **verificado con el modelo real** `conv_MLP_84.h5` (112 MB, SHA-256
`d9548ff6…`): carga en Keras, predice las tres clases y calcula Grad-CAM sobre
`conv10_thisone`. Los pesos **no se versionan**; viven en `artifacts/model/` y están ignorados
por Git.

### Activar el modelo en una copia nueva

1. Coloca el artefacto autorizado en `artifacts/model/conv_MLP_84.h5`.
2. Instala el extra: `make install-ml` (`uv sync --extra ml`).
3. Edita `.env`: `ML_DEMO_MODE=False`.
4. Verifica:

   ```bash
   make model-status
   uv run python manage.py model_status --predict /ruta/radiografia.dcm
   ```
5. Procesa un estudio desde la interfaz. El resultado debe indicar **Modelo entrenado** y
   **Grad-CAM**, no “demostración”.

Sin pesos, la aplicación sigue en **modo demostración**: una heurística docente calcula una
distribución y un mapa de referencia. La pantalla, el PDF y la bitácora lo etiquetan como
demostración. **No se inventan resultados clínicos.**

> El repositorio original menciona `WilhemNet86.h5`; las diapositivas y el artefacto del curso
> usan `conv_MLP_84.h5`. Son nombres distintos: verifica siempre el archivo y el orden de
> clases (`0 bacteriana`, `1 normal`, `2 viral`).

Detalle y Model Card en [`docs/modelo.md`](docs/modelo.md).

## Despliegue en Railway

### Despliegue actual

Railway está conectado al repositorio **`javier-henao/UAO-Neumonia`**, rama `main`. Cada push
a `main` construye y despliega la imagen desde el código y el `Dockerfile` versionados en
GitHub; no se usa `railway up` para publicar.

- URL: **https://uao-neumonia-production.up.railway.app/**
- Salud: **https://uao-neumonia-production.up.railway.app/salud/**
- El modelo `conv_MLP_84.h5` vive en el volumen `/app/data`, no en Git.
- Las radiografías y los PDF viven en `/app/data/media`.
- La base de datos es el PostgreSQL administrado por Railway.

### Configurar desde cero

1. Crea un proyecto en Railway y agrega PostgreSQL.
2. Conecta el repositorio; Railway detecta `Dockerfile` y `railway.json`.
3. Define variables:
   - `DJANGO_SECRET_KEY` (obligatoria, distinta a la de desarrollo).
   - `DJANGO_ALLOWED_HOSTS` con el dominio de Railway.
   - `DJANGO_CSRF_TRUSTED_ORIGINS=https://<dominio>`.
   - `DATABASE_URL` (la inyecta Railway).
   - `ML_DEMO_MODE=False` si vas a usar el modelo real.
   - Variables SMTP si se enviará correo real.
4. Agrega un volumen persistente montado en `/app/data` y sube
   `model/conv_MLP_84.h5`; configura `ML_MODEL_PATH=/app/data/model/conv_MLP_84.h5` y
   `DJANGO_MEDIA_ROOT=/app/data/media`.
5. Verifica `/salud/` (`model_available: true`) y ejecuta `python manage.py createsuperuser`
   desde la consola.

Conecta el servicio al repositorio para que cada push despliegue:

```bash
railway service source connect \
  --repo javier-henao/UAO-Neumonia \
  --branch main \
  --service uao-neumonia
```

El contenedor aplica migraciones y `collectstatic` al arrancar (`scripts/start.sh`).

### Prueba local con Docker

```bash
docker compose up --build
```

Abre `http://localhost:8765/`. Requiere Docker Desktop.

## Estructura del repositorio

```text
UAO-Neumonia/
├── manage.py
├── src/
│   ├── config/              # settings, urls, wsgi, asgi
│   ├── core/                # portada, panel, salud, middleware
│   ├── accounts/            # usuario, roles, autenticación
│   ├── patients/            # pacientes y portal
│   ├── studies/             # estudios, servicios, eventos
│   ├── reports/             # PDF, correo, entregas
│   └── ml/                  # pipeline de imágenes
├── templates/               # plantillas Django
├── static/                  # CSS, JS, fuentes Atkinson
├── tests/                   # 294 pruebas
├── specs/                   # especificaciones y criterios de aceptación
├── .opencode/               # MCP Engram, permisos y skill auditada
├── docs/                   # arquitectura, modelo, TDD, auditorías, legado, comandos e informe
│   └── figures/informe/    # portada, diagramas y capturas del informe final
├── MANUAL_EQUIPO.md         # manual vivo para Daniela, Jorge y Javier
├── scripts/                 # start.sh y generadores del informe (portada, figuras, DOCX)
├── .github/                 # CI, PR, issues, Dependabot
├── Dockerfile
├── docker-compose.yml
├── railway.json
├── Makefile
├── CONSTITUTION.md
└── pyproject.toml
```

## CRISP-DM y ASUM-DM

**CRISP-DM** ordena el trabajo: comprensión del negocio y los datos, preparación, modelado,
evaluación y despliegue. La preparación de imágenes está aislada y probada; el ciclo vuelve al
inicio cuando cambian los datos o el modelo.

**ASUM-DM** aporta la auditoría: código en Git, datos y pesos fuera del repositorio, informes
versionados y bitácora por estudio. `CONSTITUTION.md` es la fuente única de verdad y registra
las decisiones técnicas.

## Privacidad y límites

- Las imágenes y los PDF no son públicos; se sirven por vistas autenticadas.
- El acceso del paciente exige consentimiento de datos; el correo exige autorización expresa.
- Los datos de demostración son sintéticos.
- No se usan imágenes para entrenar sin autorización específica y protocolo ético.
- El proyecto sigue los principios de la Ley 1581 de 2012 (Colombia) y las políticas de la
  Universidad Autónoma de Occidente.
- No es un dispositivo médico. Ante síntomas respiratorios, busca atención profesional.

## Contribución

Lee [`CONTRIBUTING.md`](CONTRIBUTING.md) y [`CONSTITUTION.md`](CONSTITUTION.md). Usa
Conventional Commits, abre un Pull Request con la plantilla y asegúrate de que `make check`
pase. No incluyas datos clínicos reales, pesos ni secretos en el repositorio.

## Manual del equipo

El proyecto tiene un manual vivo para los integrantes en
**[MANUAL_EQUIPO.md](MANUAL_EQUIPO.md)**. Explica la puesta en marcha, los comandos, la
arquitectura, el modelo, el flujo de PRs, el despliegue en Railway y los problemas frecuentes.
Cualquier PR que cambie código o infraestructura debe actualizarlo; la CI lo verifica con el
workflow `Manual del equipo`.

## Informe final

El informe final para el docente está en
[`docs/INFORME_FINAL_UAO_NEUMONIA.docx`](docs/INFORME_FINAL_UAO_NEUMONIA.docx), con su fuente
Markdown en [`docs/INFORME_FINAL_UAO_NEUMONIA.md`](docs/INFORME_FINAL_UAO_NEUMONIA.md) y sus
figuras en `docs/figures/informe/`. Para regenerarlo desde cero:

```bash
make informe     # portada UAO + diagramas + DOCX
make commands    # verifica docs/COMANDOS.md
make audit       # check + commands + auditoría del informe
```

## Licencia y créditos

Licencia MIT. Ver [`LICENSE`](LICENSE).

Proyecto original: Isabella Torres Revelo y Nicolás Díaz Salazar, repositorio
[`dalquinones/UAO-Neumonia`](https://github.com/dalquinones/UAO-Neumonia). Esta adaptación web
conserva el flujo académico y añade Django, PostgreSQL, PDF versionado, correo, auditoría y
pruebas automatizadas.

Curso: Desarrollo de Proyectos de Inteligencia Artificial, Universidad Autónoma de Occidente,
2026-6B. Profesor: Jan Polanco Velasco.
