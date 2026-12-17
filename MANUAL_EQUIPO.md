# Manual del equipo — UAO Neumonía

> **Documento vivo.** Última actualización: **2026-12-16**. Versión **1.2**.
>
> Si un cambio toca código, comandos, arquitectura, modelo, CI o despliegue, este archivo se
> actualiza **en el mismo Pull Request**. La regla se verifica en CI y en la plantilla de PR.

## 1. Qué es el proyecto

UAO Neumonía es una plataforma web educativa para apoyar la lectura de radiografías de tórax.
Recibe DICOM, JPEG o PNG, ejecuta un modelo de tres clases (`bacteriana`, `normal`, `viral`),
genera un mapa Grad-CAM y permite que un profesional revise, publique y entregue un informe
PDF trazable. El paciente consulta únicamente sus propios estudios publicados.

No es un dispositivo médico. No emite diagnósticos definitivos y no reemplaza la lectura de un
profesional. No se usan datos reales en el repositorio.

| Dato        | Valor                                                                     |
| ----------- | ------------------------------------------------------------------------- |
| Curso       | Desarrollo de Proyectos de Inteligencia Artificial, UAO 2026-6B           |
| Repositorio | https://github.com/javier-henao/UAO-Neumonia (privado)                    |
| Aplicación | https://uao-neumonia-production.up.railway.app/                           |
| Salud       | https://uao-neumonia-production.up.railway.app/salud/                     |
| Stack       | Python 3.13, Django 6.1.4 en uv.lock (base 5.2+), PostgreSQL 17, TensorFlow 2.22 opcional, Railway |
| Estado      | Funcional en local y en Railway; CI de main en rojo al corte por aviso EMAIL_* de Django 6.1.4 (corrección en el PR del informe) |

## 2. Equipo y responsabilidades

Las responsabilidades son un punto de partida; el equipo puede rotarlas. Lo importante es que
cada PR tenga un responsable y una revisión.

| Persona          | GitHub                     | Responsabilidad principal                                    | Respaldo         |
| ---------------- | -------------------------- | ------------------------------------------------------------ | ---------------- |
| Javier Henao     | `@javier-henao`          | Arquitectura, backend, modelo, Railway y repositorio         | Daniela / Jorge  |
| Daniela Olave    | `@danielaolave-dot`      | Interfaz, accesibilidad, flujo del paciente y documentación | Jorge / Javier   |
| Jorge Gutiérrez | `@jorgeenrgutierrez-gif` | Pruebas, validación de datos, revisión de PRs y QA         | Daniela / Javier |

**Regla de revisión:** ningún cambio se fusiona sin que otra persona lo haya leído. Si el
cambio toca el modelo, la privacidad o el PDF, la revisión es obligatoria antes del merge.

## 3. Accesos y enlaces

| Recurso                       | Dónde                             | Quién administra |
| ----------------------------- | ---------------------------------- | ----------------- |
| Repositorio GitHub            | `javier-henao/UAO-Neumonia`      | Javier            |
| Proyecto Railway              | `uao-neumonia`                   | Javier            |
| Modelo local                  | `artifacts/model/conv_MLP_84.h5` | Javier            |
| Volumen Railway               | `/app/data` (modelo + media)     | Javier            |
| Credenciales de administrador | Canal seguro, no en Git            | Javier            |
| SMTP                          | Pendiente de configurar            | Javier            |

No escribas contraseñas, tokens, datos de pacientes ni el archivo `.h5` en el repositorio.

## 4. Regla de actualización de este manual

Este manual se actualiza **cuando cambie el proyecto**. No es un documento de una sola vez.

| Si cambia…                                | Actualiza esta sección           |
| ------------------------------------------ | --------------------------------- |
| Un comando del `Makefile`                | 6. Comandos                       |
| Una variable de entorno o `.env.example` | 5. Puesta en marcha y 13. Railway |
| La arquitectura, apps o módulos           | 7. Arquitectura                   |
| Un rol, permiso o flujo                    | 8. Flujos de la aplicación       |
| El modelo, sus pesos o el modo demo        | 9. Modelo                         |
| El PDF, el correo o la auditoría          | 10. PDF, correo y trazabilidad    |
| Las pruebas o la CI                        | 11. Calidad y CI                  |
| MCP, skills, permisos o TDD               | 18. OpenCode, MCP y skills        |
| Las reglas de ramas, PR o merge            | 12. Git y PRs                     |
| Railway, el dominio o los volúmenes       | 13. Railway desde GitHub          |
| Un integrante o una responsabilidad        | 2. Equipo                         |
| Cualquier cambio relevante                 | 17. Registro de cambios           |

**Cómo se hace:** agrega una fila en el registro de cambios, ajusta las secciones afectadas y
menciona el manual en la descripción del PR. La workflow `Manual del equipo` falla si un PR
modifica `src/`, `templates/`, `static/`, `Dockerfile`, `railway.json`, `Makefile`,
`pyproject.toml` o `.github/workflows/` sin tocar `MANUAL_EQUIPO.md`.

## 5. Puesta en marcha local

### Requisitos

- Python 3.13 y [`uv`](https://docs.astral.sh/uv/)
- PostgreSQL 17
- `make` y Git
- Opcional: TensorFlow para el modelo real (`make install-ml`)

### macOS / Linux

```bash
git clone git@github.com:javier-henao/UAO-Neumonia.git
cd UAO-Neumonia

createdb uao_neumonia          # si ya existe, ignora el error
cp .env.example .env

make install                   # uv sync
make migrate
make seed                      # datos sintéticos opcionales
make run                       # http://127.0.0.1:8765/
```

### Windows

El proyecto se probó en macOS. En Windows se recomienda **WSL2** con Ubuntu y repetir los
comandos de macOS. Si usas PowerShell nativo, necesitas `make` (Git Bash/Chocolatey),
PostgreSQL en el `PATH` y `uv`; no está garantizado.

### Variables mínimas de `.env`

```bash
DJANGO_SECRET_KEY=una-clave-larga-y-única
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,[::1],testserver
DATABASE_URL=postgres://localhost:5432/uao_neumonia
ML_DEMO_MODE=True
DJANGO_EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

Nunca subas `.env`. Está en `.gitignore`.

## 6. Comandos del día a día

```bash
make help           # lista los targets
make install        # dependencias base
make install-ml     # TensorFlow para el modelo real
make migrate        # migraciones
make seed           # datos sintéticos de demostración
make run            # servidor local en 8765
make test           # pytest
make test-cov       # pytest + cobertura
make check          # lint + formato + tipos + pruebas
make model-status   # diagnóstico del .h5
make email-test TO=correo@ejemplo.com
make scan-skill     # audita la skill con SkillSpector
make pr-merge PR=123
make informe        # portada, diagramas y DOCX del informe final
make commands       # verifica docs/COMANDOS.md
make audit          # check + commands + auditoría del informe
```

Antes de abrir un PR: `make check` debe estar en verde. La referencia completa de targets, scripts,
extras, variables y endpoints está en [`docs/COMANDOS.md`](docs/COMANDOS.md).

## 7. Arquitectura

```text
Navegador
   │ HTTPS
   ▼
Django (Gunicorn)
   ├── core       → portada, panel, salud, middleware
   ├── accounts   → usuario, rol, autenticación por correo
   ├── patients   → paciente, consentimiento, portal
   ├── studies    → estudio, inferencia, eventos, archivos privados
   ├── reports    → PDF versionado, correo, entregas
   └── ml         → read_img, preprocess_img, load_model, grad_cam, integrator, ui
        │
        ├── PostgreSQL (metadatos, versiones, auditoría)
        └── Volumen / almacenamiento privado (radiografías, mapas, PDF)
```

### Apps y responsabilidades

| App          | Responsabilidad                            | No hace                |
| ------------ | ------------------------------------------ | ---------------------- |
| `core`     | Portada, panel, salud, middleware          | Inferencia             |
| `accounts` | Usuario, roles, login por usuario o correo | Datos clínicos        |
| `patients` | Paciente, consentimientos, portal          | PDF                    |
| `studies`  | Estudio, carga, orquestación, eventos     | Renderizar PDF         |
| `reports`  | PDF, correo, entregas                      | Leer imágenes crudas  |
| `ml`       | Pipeline de imágenes y explicabilidad     | Acceso a base de datos |

### Modelo de datos

```text
User 1 ─── 0..1 Patient 1 ─── * Study 1 ─── * ClinicalReport 1 ─── * EmailDelivery
                                             │
                                             └── * StudyEvent (bitácora)
```

- `Patient.cedula` es única.
- `Study` usa UUID público y guarda la huella SHA-256, clase, probabilidad, versión del modelo,
  modo de inferencia, revisión y estado.
- `ClinicalReport` versiona los PDF; reimprimir crea `v2`, `v3`, etc.
- `StudyEvent` registra creación, inferencia, consulta, publicación, generación, descarga,
  reimpresión, correo y acceso denegado.

## 8. Flujos de la aplicación

### Profesional

1. Registra al paciente con cédula, correo y consentimientos.
2. Carga una radiografía DICOM/JPEG/PNG.
3. El sistema preprocesa y predice; muestra la imagen y Grad-CAM.
4. El profesional escribe impresión diagnóstica y recomendaciones.
5. Publica: el paciente ya puede ver el estudio.
6. Genera el PDF, lo descarga o lo envía por correo si hay autorización.
7. Cada versión del PDF y cada evento quedan registrados.

### Paciente

1. Recibe una cuenta del portal creada por el profesional.
2. Entra con su usuario o correo.
3. Ve solo sus estudios publicados, con imagen, mapa, impresión y recomendaciones.
4. Descarga el PDF titulado con su cédula.

### Administración

Django Admin (`/admin/`) para usuarios, pacientes, estudios, informes y entregas. Los roles se
validan también en cada vista y descarga; el admin no es la única barrera.

## 9. Modelo

| Elemento         | Valor                                           |
| ---------------- | ----------------------------------------------- |
| Artefacto        | `conv_MLP_84.h5`                              |
| Tamaño          | 112.4 MB                                        |
| SHA-256          | `d9548ff6fd2c…`                              |
| Entrada / salida | `(None, 512, 512, 1)` / `(None, 3)`         |
| Capa Grad-CAM    | `conv10_thisone`                              |
| Clases           | `0` bacteriana, `1` normal, `2` viral     |
| Modo local       | `ML_DEMO_MODE=False` con TensorFlow instalado |
| Modo Railway     | modelo en `/app/data/model/conv_MLP_84.h5`    |

### Activar el modelo real

```bash
mkdir -p artifacts/model
cp /ruta/conv_MLP_84.h5 artifacts/model/
make install-ml
# .env: ML_DEMO_MODE=False
make model-status
uv run python manage.py model_status --predict /ruta/radiografia.dcm
```

Sin pesos, la app funciona en **modo demostración**: una heurística docente genera una
distribución y un mapa de referencia, siempre etiquetados como demo. No se inventan resultados.

**Límite:** el modelo no está validado clínicamente. En pruebas, el Grad-CAM puede concentrarse
en bordes o material externo; la revisión profesional es obligatoria.

## 10. PDF, correo y trazabilidad

- PDF en ReportLab con paciente, cédula, edad, fecha, resultado, probabilidad, versión del
  modelo, radiografía, Grad-CAM, impresión, recomendaciones y aviso educativo.
- El archivo descargado se llama `<cedula>.pdf`; internamente se versiona en
  `reports/<cedula>/<estudio>/informe-vN.pdf`.
- El correo adjunta el PDF solo si el paciente registró correo y autorizó el envío.
- El backend local por defecto es **consola**: imprime el correo en el log y **no lo envía**.
  La interfaz lo marca como “simulado”.
- Para SMTP real configura `.env` y prueba con `make email-test TO=...`.
- `EmailDelivery` guarda cada intento; `StudyEvent` registra el evento.
- Railway usa backend de consola hasta que se configure SMTP.

## 11. Calidad y CI

- **294 pruebas** con pytest y patrón AAA.
- Ruff para lint/formato, `ty` para tipos, pre-commit y GitHub Actions.
- `pytest` corre con `filterwarnings = error`: un warning no ignorado puede romper el build.
- **Django 6.1.4:** el bump de Dependabot (#7) marcó `EMAIL_*` como deprecado. `pytest` ignora solo
  los avisos `RemovedInDjango2028Warning` de `EMAIL_*` y `get_connection()`; migrar a `MAILERS`
  antes de Django 2028 es deuda técnica registrada en el informe final.
- La CI corre con PostgreSQL de servicio, `uv sync --frozen`, Ruff, `ty` y pytest.
- El workflow `Manual del equipo` exige actualizar este archivo en PRs que tocan código o
  infraestructura.
- **Informe final:** `docs/INFORME_FINAL_UAO_NEUMONIA.md` y `.docx`; se regeneran con
  `make informe`, se verifican con `make commands` y `make audit`.
- Antes de pedir revisión: `make check` y `uv run pre-commit run --all-files`.

### Spec y TDD

- Spec: [`specs/001-validacion-preprocesamiento/spec.md`](specs/001-validacion-preprocesamiento/spec.md).
- Plan: [`specs/001-validacion-preprocesamiento/plan.md`](specs/001-validacion-preprocesamiento/plan.md).
- Tareas: [`specs/001-validacion-preprocesamiento/tasks.md`](specs/001-validacion-preprocesamiento/tasks.md).
- Evidencia rojo → verde → refactor:
  [`docs/tdd/2026-12-07-validacion-preprocesamiento.md`](docs/tdd/2026-12-07-validacion-preprocesamiento.md).

Regla: primero se escribe la prueba que falla, luego el código mínimo y después el refactor.
No se elimina ninguna prueba existente.

```bash
make check
uv run pre-commit run --all-files
```

## 12. Git y PRs

### Ramas

`feat/...`, `fix/...`, `docs/...`, `refactor/...`, `test/...`, `chore/...`. No trabajes
directamente sobre `main`.

### Commits

Conventional Commits en imperativo y español:

```text
feat: agregar filtro por estado
fix: corregir nombre del PDF
docs: actualizar manual del equipo
test: cubrir envío simulado
chore: actualizar dependencias
```

### Pull Request

1. Actualiza `main` y crea la rama.
2. Implementa y actualiza pruebas.
3. Actualiza `MANUAL_EQUIPO.md` y `CONSTITUTION.md` si aplica.
4. Ejecuta `make check`.
5. Abre el PR con la plantilla y pide revisión a otro integrante.
6. Espera CI en verde.
7. Fusiona con **squash and merge** y elimina la rama:

```bash
make pr-merge PR=123
# gh pr merge 123 --squash --delete-branch
```

El repositorio tiene `delete_branch_on_merge=true`; la rama se borra automáticamente. El
workflow `Eliminar rama fusionada` es el respaldo.

### Reglas de merge

- No se fusiona con CI rojo.
- No se suben secretos, datos reales, `.env` ni el `.h5`.
- Un PR debe contar una historia; no mezcles refactor, feature y formato masivo.
- Si cambias arquitectura, actualiza `CONSTITUTION.md` y este manual.

## 13. Railway desde GitHub

Railway está conectado al repositorio `javier-henao/UAO-Neumonia`, rama `main`. **Cada push a
`main` construye y despliega desde GitHub**; no se usa `railway up` para publicar.

| Elemento      | Valor                                                 |
| ------------- | ----------------------------------------------------- |
| URL           | https://uao-neumonia-production.up.railway.app/       |
| Salud         | https://uao-neumonia-production.up.railway.app/salud/ |
| Fuente        | GitHub `javier-henao/UAO-Neumonia`, `main`        |
| Dockerfile    | `Dockerfile` del repositorio                        |
| Volumen       | `/app/data` (modelo y media)                        |
| Modelo        | `/app/data/model/conv_MLP_84.h5`                    |
| Media         | `/app/data/media`                                   |
| Base de datos | PostgreSQL de Railway                                 |

### Variables del servicio

```text
DJANGO_SECRET_KEY=<secreto>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=.railway.app,localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=https://*.railway.app
DATABASE_URL=${{Postgres.DATABASE_URL}}
ML_DEMO_MODE=False
ML_MODEL_PATH=/app/data/model/conv_MLP_84.h5
DJANGO_MEDIA_ROOT=/app/data/media
DJANGO_EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend   # cambiar a SMTP para enviar
```

### Operación

```bash
railway status
railway logs -s uao-neumonia
railway deployment list -s uao-neumonia
railway service source connect --repo javier-henao/UAO-Neumonia --branch main --service uao-neumonia
```

- El contenedor aplica migraciones, `collectstatic` y arranca Gunicorn (`scripts/start.sh`).
- Healthcheck: `/salud/` debe responder `database: ok`, `model_available: true`.
- Si el modelo no aparece, revisa el volumen y `ML_MODEL_PATH`; no lo subas a Git.
- Si hay `DisallowedHost` o error CSRF, revisa `DJANGO_ALLOWED_HOSTS` y
  `DJANGO_CSRF_TRUSTED_ORIGINS`.
- Credenciales de administrador: solicitarlas a Javier por canal seguro.

## 14. Seguridad y datos

- No subas radiografías reales, datos de pacientes, `.env`, tokens ni el `.h5`.
- Las imágenes y PDF se sirven por vistas autenticadas; `MEDIA_URL` no es público.
- El paciente solo ve estudios publicados de su propia cédula.
- El correo exige consentimiento.
- Cada acceso denegado, descarga, reimpresión o envío queda en la bitácora.
- En producción: `DEBUG=False`, `SECRET_KEY` única, HTTPS, cookies seguras.
- Ante una duda de privacidad, detén el cambio y consulta al equipo.

## 15. Problemas frecuentes

| Síntoma                                   | Causa probable                            | Solución                                                            |
| ------------------------------------------ | ----------------------------------------- | -------------------------------------------------------------------- |
| `connection refused` a PostgreSQL        | Servicio apagado                          | `pg_isready`; inicia PostgreSQL o `docker compose up db`         |
| `database "uao_neumonia" does not exist` | No se creó                               | `createdb uao_neumonia`                                            |
| `DisallowedHost`                         | Host no permitido                         | Agrega el dominio a `DJANGO_ALLOWED_HOSTS`                         |
| Error CSRF en Railway                      | Origen no confiable                       | Agrega `https://<dominio>` a `DJANGO_CSRF_TRUSTED_ORIGINS`       |
| El modelo no carga                         | Sin pesos o sin TensorFlow                | `make install-ml`, revisa `ML_MODEL_PATH`, `make model-status` |
| Predicción “demo”                       | `ML_DEMO_MODE=True`                     | Cambia a `False` y reinicia                                        |
| El correo no llega                         | Backend consola                           | Configura SMTP y ejecuta `make email-test`                         |
| PDF no aparece                             | Estudio sin publicar o sin informe        | Publica y genera el PDF                                              |
| El paciente no entra                       | Sin cuenta de portal                      | Créala desde el expediente del paciente                             |
| Puerto 8765 ocupado                        | Otro proceso                              | `lsof -i :8765`; usa otro puerto                                   |
| Railway no despliega                       | Push no llegó a `main` o build falló  | Revisa `railway logs` y la pestaña Actions                        |
| CI rojo por manual                         | PR tocó código sin actualizar el manual | Actualiza `MANUAL_EQUIPO.md` y registra el cambio                  |

## 16. Checklist antes de fusionar

- [ ] `make check` en verde.
- [ ] Pruebas nuevas o actualizadas para el cambio.
- [ ] `MANUAL_EQUIPO.md` actualizado y con una fila nueva en el registro.
- [ ] `CONSTITUTION.md` actualizado si cambió arquitectura, stack o proceso.
- [ ] Sin secretos, datos reales, `.env` ni `.h5`.
- [ ] Accesibilidad revisada: teclado, foco, contraste, modo oscuro.
- [ ] PDF conserva `<cedula>.pdf` y versionado.
- [ ] Bitácora registra las acciones nuevas.
- [ ] CI en verde y revisión de otro integrante.
- [ ] Merge con squash y rama eliminada.

## 17. Registro de cambios

| Fecha      | Versión | Cambio                                                                                                 | Autor        |
| ---------- | -------- | ------------------------------------------------------------------------------------------------------ | ------------ |
| 2026-12-07 | 1.0      | Manual inicial: equipo, arquitectura, comandos, modelo real, CI, Railway desde GitHub y regla de ramas | Javier Henao |
| 2026-12-07 | 1.1      | Validación NaN/Inf, spec y TDD, MCP Engram, skill auditada SAFE, permisos OpenCode y 294 pruebas | Javier Henao |
| 2026-12-16 | 1.2      | Informe final Word con branding UAO, generadores reproducibles, docs/COMANDOS.md, targets informe, commands y audit, filtro de deprecación EMAIL_* de Django 6.1.4 | Javier Henao |

> Agrega una fila por cada actualización. No borres el historial.

## 18. OpenCode, MCP y skills

### Spec y TDD

La mejora de validación de imágenes está especificada en
[`specs/001-validacion-preprocesamiento/spec.md`](specs/001-validacion-preprocesamiento/spec.md).
El ciclo aplicado fue **rojo → verde → refactor**:

1. Se agregaron pruebas para `NaN`, infinitos, arreglo vacío y salida finita.
2. Se confirmó que tres fallaban (`DID NOT RAISE` y `cv2.error`).
3. Se implementó `_validate_array` y se capturó `PreprocessError` en `create_study`.
4. Se limpiaron warnings y se ejecutó `make check`.

Evidencia completa en
[`docs/tdd/2026-12-07-validacion-preprocesamiento.md`](docs/tdd/2026-12-07-validacion-preprocesamiento.md).

### MCP Engram

Instalación en macOS:

```bash
brew tap gentleman-programming/tap
brew install gentleman-programming/tap/engram
```

El proyecto declara el MCP en [`.opencode/opencode.json`](.opencode/opencode.json):

```json
{
  "mcp": {
    "servers": {
      "engram": {
        "type": "local",
        "command": ["engram", "mcp"]
      }
    }
  }
}
```

Verificación:

```bash
opencode mcp list
# ✓ engram  connected
engram search "preprocesamiento" --project uao-neumonia
```

La decisión está guardada como memoria `#1` del proyecto `uao-neumonia`. Evidencia:
[`docs/engram/2026-12-07-validacion-preprocesamiento.md`](docs/engram/2026-12-07-validacion-preprocesamiento.md).

### Permisos de OpenCode

- Todo comando shell se permite por defecto.
- `git push` pide confirmación.
- `git push --force`, `git reset --hard`, `rm -rf` y `sudo` están bloqueados.
- Los comandos de lectura, pruebas, Ruff y `make check` no piden confirmación.

### Skill auditada

La skill del proyecto vive en
[`.opencode/skills/radiografia-segura/SKILL.md`](.opencode/skills/radiografia-segura/SKILL.md).
Se auditó con SkillSpector 2.13.9 y `--no-llm`:

```bash
uv tool install --python 3.13 git+https://github.com/NVIDIA/skillspector.git
skillspector scan .opencode/skills/radiografia-segura/ --no-llm
```

| Resultado | Valor |
|---|---|
| Recomendación | **SAFE** |
| Riesgo | 0 / LOW |
| Hallazgos | 0 |
| Scripts ejecutables | No |

Reporte: [`docs/auditorias/skillspector-radiografia-segura.md`](docs/auditorias/skillspector-radiografia-segura.md)
y su JSON adjunto.

## 19. Enlaces útiles

- [README](README.md)
- [Constitución](CONSTITUTION.md)
- [Arquitectura](docs/arquitectura.md)
- [Modelo](docs/modelo.md)
- [Publicación y GitHub](docs/publicacion.md)
- [Contribución](CONTRIBUTING.md)
- [Comandos](docs/COMANDOS.md)
- [Informe final (fuente Markdown)](docs/INFORME_FINAL_UAO_NEUMONIA.md)
- [Informe final (Word)](docs/INFORME_FINAL_UAO_NEUMONIA.docx)
- [Repositorio](https://github.com/javier-henao/UAO-Neumonia)
- [Aplicación en Railway](https://uao-neumonia-production.up.railway.app/)
