# CONSTITUTION — UAO Neumonía

> **Verdad central del proyecto.** Este documento define el propósito, el stack, la
> estructura, las convenciones y el flujo de trabajo de `UAO Neumonía`. Si algo aquí
> contradice al código, el código manda **y este archivo se actualiza** en el mismo commit.

> ⚠️ **Directiva de mantenimiento:** todo cambio significativo (funcionalidad, arquitectura,
> dependencia o proceso) se registra aquí y en el historial de decisiones, dentro del mismo
> commit o Pull Request.

---

## 0. Identidad del proyecto

| Campo | Valor |
|-------|-------|
| **Nombre** | UAO Neumonía |
| **Descripción** | Plataforma clínica educativa para el apoyo al diagnóstico de neumonía con Grad-CAM, Django y trazabilidad auditable. |
| **Repositorio** | `https://github.com/<usuario>/uao-neumonia` (pendiente de publicar) |
| **Autoría** | Javier Henao — javier.henao@outlook.com |
| **Licencia** | MIT |
| **Rama principal** | `main` |
| **Estado** | MVP funcional local con modelo real verificado |

## 1. Propósito y no-propósito

### Propósito

Convertir el detector de neumonía original de escritorio en una aplicación web
multiusuario que permita a un profesional registrar pacientes, procesar radiografías,
revisar el resultado y publicar un informe PDF trazable, y a cada paciente consultar
únicamente sus propios estudios e informes.

El proyecto demuestra el ciclo completo de un proyecto de IA: comprensión del problema,
preparación reproducible de imágenes, inferencia, explicabilidad con Grad-CAM, revisión
humana, entrega y auditoría.

### No-propósito

No es un dispositivo médico, no emite diagnósticos definitivos, no reemplaza una lectura
radiológica y no debe usarse con pacientes reales sin validación clínica, comité de ética
y las certificaciones sanitarias correspondientes.

## 2. Alcance

### Dentro del alcance

- Registro de pacientes con cédula, consentimiento de datos y autorización de correo.
- Carga de radiografías DICOM, JPEG y PNG.
- Pipeline de preprocesamiento de 512 × 512 con CLAHE y normalización.
- Inferencia con modelo `.h5` cuando los pesos estén disponibles; modo demostración
  claramente etiquetado cuando no lo estén.
- Explicabilidad con Grad-CAM o mapa de referencia en modo demo.
- Panel del profesional, portal del paciente y administración por Django Admin.
- Informe PDF titulado con la cédula, con imágenes, impresión y recomendaciones.
- Versionado de informes y reimpresión sin sobrescribir.
- Envío del PDF por correo con consentimiento previo y registro de cada intento.
- Bitácora por estudio: creación, inferencia, consulta, publicación, generación,
  descarga, reimpresión, envío y acceso denegado.
- Interfaz responsive mobile-first con temas claro, oscuro y sistema.

### Fuera del alcance (por ahora)

- Entrenamiento o reentrenamiento del modelo dentro de la aplicación.
- Integración con HL7/FHIR, PACS o historia clínica institucional.
- Firma electrónica certificada o autenticación de dos factores.
- Aplicación móvil nativa.
- Analítica avanzada de subgrupos y monitoreo de deriva en producción.

## 3. Stack técnico

| Categoría | Tecnología |
|-----------|------------|
| **Lenguaje** | Python 3.13+ |
| **Framework web** | Django 6.1.4 en `uv.lock` (base 5.2+; bump de Dependabot #7) |
| **Base de datos** | PostgreSQL 17 |
| **Gestor de paquetes y entorno** | `uv` (prohibido `pip` y `requirements.txt`) |
| **Tipado estático** | `ty` (con reglas de Django documentadas abajo) |
| **Testing** | `pytest`, `pytest-django`, `pytest-cov` |
| **Linting / Formato** | Ruff |
| **Pre-commit** | pre-commit |
| **PDF** | ReportLab |
| **Visión artificial** | NumPy, OpenCV headless, pydicom, Pillow |
| **Inferencia opcional** | TensorFlow 2.22 / Keras 3.16 (`make install-ml`); modelo real verificado |
| **Estáticos** | WhiteNoise |
| **Servidor** | Gunicorn |
| **Despliegue** | Docker + Railway |
| **CI** | GitHub Actions |

## 4. Estructura del repositorio

```text
UAO-Neumonia/
├── manage.py
├── src/
│   ├── config/              # settings, urls, wsgi, asgi
│   ├── core/                # portada, panel, salud, middleware, comandos
│   ├── accounts/            # usuario con rol, autenticación por correo
│   ├── patients/            # pacientes y portal
│   ├── studies/             # estudios, inferencia, eventos
│   ├── reports/             # PDF, correo y entregas
│   └── ml/                  # seis módulos del curso
├── templates/               # plantillas Django
├── static/                  # CSS, JS y fuentes Atkinson Hyperlegible
├── tests/                   # 294 pruebas
├── specs/                   # especificaciones y criterios de aceptación
├── .opencode/               # MCP Engram, permisos y skill auditada
├── docs/                    # arquitectura, modelo y material legado
├── MANUAL_EQUIPO.md         # manual vivo para Daniela, Jorge y Javier
├── scripts/start.sh         # migraciones + collectstatic + Gunicorn
├── .github/                 # CI, PR, issues, Dependabot, labels
├── Makefile
├── pyproject.toml
├── uv.lock
├── .python-version
├── Dockerfile
├── docker-compose.yml
└── railway.json
```

## 5. Convenciones de código

- **Estilo:** PEP 8 y PEP 257, impuesto por Ruff (`line-length = 100`, comillas dobles).
- **Nomenclatura:** `snake_case` para funciones y variables, `PascalCase` para clases,
  `UPPER_CASE` para constantes.
- **Pruebas:** patrón AAA (*Arrange, Act, Assert*), una idea por prueba.
- **Idioma:** interfaz, comentarios y mensajes en español; identificadores en inglés.
- **Reglas propias del dominio:**
  - La cédula es única y se normaliza sin puntos ni espacios.
  - No se registra un paciente sin consentimiento de tratamiento de datos.
  - El envío por correo exige autorización expresa y correo registrado.
  - Un paciente solo ve estudios publicados y de su propia cédula.
  - El PDF se descarga con el nombre `<cedula>.pdf`, aunque cada versión se almacene
    con un nombre interno distinto.
  - El modo demostración debe ser visible en la interfaz y en el PDF.
  - La bitácora de eventos es de solo escritura desde la aplicación.

## 6. Calidad y automatización

| Herramienta | Rol | Comando |
|-------------|-----|---------|
| `uv` | Entornos y dependencias | `make install` |
| Ruff | Lint + formato | `make lint` / `make format` |
| `ty` | Verificación de tipos | `make typecheck` |
| `pytest` | Pruebas | `make test` |
| `pre-commit` | Hooks antes de cada commit | `make pre-commit` |
| GitHub Actions | CI (PostgreSQL + lint + tipos + pruebas) | `.github/workflows/ci.yml` |

- `make check` ejecuta lint, formato, tipos y pruebas.
- `pytest` corre con `filterwarnings = error`; un warning no ignorado rompe el build. La única
  excepción es el aviso `RemovedInDjango2028Warning` de `EMAIL_*` y `get_connection()` introducido
  por Django 6.1.4; migrar la configuración de correo a `MAILERS` antes de Django 2028.
- Cada mejora relevante parte de una spec con criterios de aceptación y un ciclo TDD
  rojo → verde → refactor.
- El MCP de Engram guarda decisiones técnicas; la skill `radiografia-segura` se audita con
  SkillSpector antes de usarla.
- Ningún commit se salta los hooks (`--no-verify` prohibido salvo causa documentada).
- La CI debe estar en verde antes de fusionar un Pull Request.
- El workflow `Manual del equipo` exige actualizar `MANUAL_EQUIPO.md` en PRs que toquen
  `src/`, `templates/`, `static/`, `Dockerfile`, `railway.json`, `Makefile`,
  `pyproject.toml` o `.github/workflows/`.
- Toda dependencia entra con `uv add` o `uv add --dev`.

### Documento vivo del equipo

[`MANUAL_EQUIPO.md`](MANUAL_EQUIPO.md) explica el proyecto a Daniela, Jorge y Javier:
puesta en marcha, comandos, arquitectura, modelo, PRs, Railway y problemas frecuentes. Se
actualiza en el mismo PR del cambio y se registra en su tabla de cambios.

### Limitación conocida de `ty`

Django expone atributos dinámicos (`objects`, related managers y descriptores de campo)
que `ty` no puede inferir sin `django-stubs`. Por eso se ignoran las reglas
`missing-attribute`, `missing-union-attribute`, `invalid-assignment`,
`invalid-argument-type`, `unsupported-operator` e `incompatible-attribute-override`.
El resto del análisis de tipos sí se ejecuta. La decisión se revisa si el proyecto adopta
`django-stubs`.

## 7. Repositorio y Git

- **Remoto:** `https://github.com/javier-henao/UAO-Neumonia` (privado).
- **Rama principal:** `main`, protegida por Pull Request.
- **Estrategia:** `feat/...`, `fix/...`, `docs/...`, `refactor/...`, `test/...`, `chore/...`.
- **Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`,
  `chore:`), en imperativo y en español.
- **Identidad Git:** configuración local de cada máquina, nunca versionada.

## 8. Flujo diario

```bash
git status
make check
git add -A
git commit -m "feat: describe el cambio"
git push
```

## 9. Historial de decisiones técnicas

| Fecha | Decisión | Motivo |
|-------|----------|--------|
| 2026-12-06 | Migrar de Tkinter a Django | Requisito de versión web, multiusuario y despliegue |
| 2026-12-06 | PostgreSQL como única base de datos | Trazabilidad, integridad y despliegue en Railway |
| 2026-12-06 | Mantener los seis módulos del curso dentro de `src/ml/` | Separación de responsabilidades y evaluación |
| 2026-12-06 | Predictor demostración cuando no hay pesos | Permite probar el flujo completo sin inventar resultados clínicos |
| 2026-12-06 | TensorFlow como extra opcional | Mantiene instalación y CI livianas; el modelo real se activa con `--extra ml` |
| 2026-12-06 | PDF con ReportLab en servidor | Evita capturas de pantalla y permite titulado y versionado |
| 2026-12-06 | Medios privados servidos por vistas autenticadas | Las radiografías no pueden ser públicas |
| 2026-12-06 | Informes versionados | Reimprimir no debe sobrescribir el documento anterior |
| 2026-12-06 | Correo con consentimiento y registro de intentos | Privacidad y trazabilidad |
| 2026-12-06 | Ignorar reglas de `ty` para descriptores de Django | Evita falsos positivos sin `django-stubs` |
| 2026-12-06 | Activar `conv_MLP_84.h5` y corregir Grad-CAM para Keras 3 | El artefacto del curso estaba disponible; se verificó con DICOM y JPEG y se ajustó la lectura de `model.outputs` |
| 2026-12-07 | Railway conectado a GitHub `main` | El despliegue debe salir del código versionado, no de una carga local |
| 2026-12-07 | Crear `MANUAL_EQUIPO.md` y verificarlo en CI | Documento vivo para Daniela, Jorge y Javier; el workflow exige actualizarlo en PRs de código |
| 2026-12-07 | Validar NaN, infinitos y arreglos vacíos antes de OpenCV | El pipeline producía un tensor aparentemente válido con datos corruptos; se aplicó TDD y `PreprocessError` |
| 2026-12-07 | Conectar Engram por MCP y auditar la skill del proyecto | Memoria persistente de decisiones y skill `radiografia-segura` con resultado SAFE |

## 10. Roadmap y tareas pendientes

- [x] Estructura Django con roles profesional y paciente.
- [x] Pipeline de imágenes y Grad-CAM.
- [x] PDF clínico y envío por correo.
- [x] Bitácora por estudio y versionado de informes.
- [x] 294 pruebas automatizadas.
- [x] Docker, Compose y configuración de Railway.
- [x] Verificar los pesos autorizados (`conv_MLP_84.h5`) y el orden de clases.
- [x] Verificar Grad-CAM real con DICOM y JPEG.
- [x] Publicar el repositorio y agregar colaboradores.
- [x] Spec 001, TDD de validación, MCP Engram y skill auditada.
- [ ] Proteger `main` y abrir los Pull Requests de mejora acordados.
- [ ] Configurar SMTP real y dominio verificado.
- [ ] Validación con comité de ética antes de usar datos reales.
- [ ] Pruebas de accesibilidad con personas y lectores de pantalla.
- [ ] Monitoreo de deriva y Model Card con métricas por subgrupo.

## 11. Gobierno de datos (ASUM-DM)

| Artefacto | Dónde vive | Responsable | Versión |
|-----------|------------|-------------|---------|
| Código | Git | Equipo de desarrollo | Commit |
| Datos crudos | Fuera de Git (bucket o aula virtual) | Docente / equipo | SHA-256 por archivo |
| Pesos del modelo | Fuera de Git (`artifacts/`) | Docente / equipo | SHA-256 corto |
| Informes PDF | Almacenamiento privado | Profesional que genera | `v1`, `v2`, … |
| Eventos | PostgreSQL | Sistema | Inmutable desde la app |

## 12. Configuración local (no trackear)

La identidad Git y las claves se configuran en la máquina de cada integrante. Este
repositorio no contiene credenciales. Las variables se documentan en `.env.example` y los
secretos reales se cargan en Railway o en el `.env` local ignorado por Git.

> Guía de identidad Git automática: skill `jan-project-standard` →
> `references/git-identity.md`.
