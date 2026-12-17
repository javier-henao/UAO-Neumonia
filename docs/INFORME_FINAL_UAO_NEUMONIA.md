# Resumen ejecutivo

UAO Neumonía es una plataforma web académica de apoyo a la lectura de radiografías de tórax.
Convierte el detector de neumonía de escritorio del repositorio original dalquinones/UAO-Neumonia
en un expediente multiusuario con panel para el profesional de salud, portal para el paciente,
informes PDF versionados, explicabilidad con Grad-CAM y una bitácora auditable por estudio.

El sistema recibe imágenes DICOM, JPEG o PNG, valida el archivo, ejecuta un pipeline reproducible
de preprocesamiento (512 × 512, escala de grises, CLAHE y normalización a [0, 1]) y produce una
predicción entre tres clases: neumonía bacteriana, neumonía viral o sin neumonía. El profesional
revisa el resultado, escribe su impresión diagnóstica y sus recomendaciones, publica el informe y
genera un PDF titulado con la cédula del paciente. El paciente solo ve sus propios estudios
publicados. Cada acción relevante queda registrada con responsable, fecha, versión del modelo y
huella SHA-256 cuando corresponde.

La implementación usa Python 3.13, Django, PostgreSQL 17, Gunicorn, WhiteNoise, ReportLab y un
extra opcional de TensorFlow 2.22 / Keras 3.16 para el modelo real conv_MLP_84.h5. La interfaz es
server-side, responsive y mobile-first, con tipografía Atkinson Hyperlegible, temas claro, oscuro y
sistema, y buenas prácticas de accesibilidad. El repositorio está en GitHub (privado) y el servicio
público se despliega en Railway desde la rama main mediante Dockerfile y healthcheck /salud/.

**Estado verificado al corte (16 de diciembre de 2026):**

- Repositorio: https://github.com/javier-henao/UAO-Neumonia (privado). Commit base a887311 en main,
  30 commits y 155 archivos versionados antes de este informe.
- Servicio público: https://uao-neumonia-production.up.railway.app/ con HTTP 200.
- Salud verificada: status ok, database ok, demo_mode false, model_available true, version 0.2.0.
- Pruebas: 294 casos recolectados con pytest; en el entorno base sin el extra ml se ejecutaron 293
  aprobados y 1 omitido (requiere TensorFlow); cobertura de 89 % (1471 de 1647 sentencias).
- Calidad estática: Ruff, formato, ty y manage.py check en verde; make deploy-check solo reporta el
  aviso intencional de HSTS preload no activado.
- Hallazgo de CI: los PR de Dependabot #4 a #7 se fusionaron el 9 de diciembre y el CI de main quedó
  en rojo porque Django 6.1.4 marcó como deprecados los ajustes EMAIL_* y pytest usa
  filterwarnings = error. Este PR del informe incorpora un filtro específico para ese aviso, deja
  make check en verde y documenta la deuda de migrar a MAILERS antes de Django 2028.

## Pitch de 60 segundos

> UAO Neumonía es una plataforma web educativa que ayuda a organizar la segunda lectura de
> radiografías de tórax sin sustituir al profesional. El médico registra al paciente, carga un DICOM,
> JPEG o PNG y obtiene una probabilidad con un mapa de calor Grad-CAM. Luego revisa, escribe su
> impresión y sus recomendaciones, publica el informe y entrega un PDF titulado con la cédula, con
> versiones que no se sobrescriben. El paciente entra a su portal y solo ve sus estudios publicados.
> Todo queda en PostgreSQL y en una bitácora auditable. Es un proyecto académico de la UAO:
> no es un dispositivo médico, no emite diagnósticos y distingue con claridad cuándo usa el modelo
> entrenado y cuándo trabaja en modo demostración.

# 1. Ficha del proyecto y estado verificado al corte

**Tabla 1. Ficha institucional y técnica del proyecto.**

| Parámetro | Valor |
|---|---|
| Nombre | UAO Neumonía |
| Descripción | Plataforma web educativa para el apoyo a la lectura de radiografías de tórax con Grad-CAM, Django y trazabilidad auditable |
| Institución | Universidad Autónoma de Occidente (UAO) |
| Facultad | Facultad de Ingeniería |
| Curso | Desarrollo de Proyectos de Inteligencia Artificial · 2026-6B |
| Docente | Jan Polanco Velasco |
| Equipo | Daniela Olave Alarcón · Jorge Enrique Gutiérrez Ramírez · Javier Henao Hernández |
| Repositorio | https://github.com/javier-henao/UAO-Neumonia (privado) |
| Servicio público | https://uao-neumonia-production.up.railway.app/ |
| Endpoint de salud | https://uao-neumonia-production.up.railway.app/salud/ |
| Licencia del código | MIT (Copyright 2026 Javier Henao) |
| Versión del paquete | 0.2.0 en pyproject.toml y en /salud/ |
| Enfoque técnico clave | Django server-side + pipeline de imágenes con Grad-CAM (TensorFlow/Keras) |
| Fecha de corte | 16 de diciembre de 2026 |
| Rama y commit base | main en a887311 (antes de este PR documental) |

## 1.1 Problema, usuarios y propuesta de valor

El punto de partida era una aplicación de escritorio con Tkinter que abría una ventana, dependía de
capturas de pantalla para el PDF, guardaba un CSV y no distinguía usuarios ni conservaba versiones.
Tampoco tenía pruebas automatizadas ni un entorno reproducible, y su código tenía fallos de arranque
documentados en docs/legacy/README.md. Para un curso de proyectos de IA eso deja por fuera la
revisión profesional, la privacidad, la trazabilidad y la operación.

La propuesta de valor es convertir ese prototipo en un flujo clínico-académico completo y verificable:
cada estudio tiene paciente, imagen, inferencia, revisión humana, informe versionado, entrega y
bitácora. La decisión clínica sigue siendo humana; el sistema organiza la evidencia y deja rastro.

**Tabla 2. Usuarios, necesidades y respuesta del sistema.**

| Usuario | Necesidad | Respuesta de UAO Neumonía | Evidencia principal |
|---|---|---|---|
| Profesional de salud | Registrar pacientes, cargar estudios, revisar y publicar informes | Panel, expediente, carga validada, resultado, mapa, formulario de publicación y PDF | src/patients/views.py, src/studies/views.py, src/reports/views.py |
| Paciente | Ver solo sus estudios publicados y descargar su informe | Portal con historial filtrado por cédula y publicación, descarga del PDF y datos personales | src/patients/views.py, src/studies/models.py |
| Administración | Gestionar usuarios, pacientes, estudios, informes y entregas | Django Admin con seis modelos registrados y campos de auditoría en solo lectura | src/accounts/admin.py, src/patients/admin.py, src/studies/admin.py, src/reports/admin.py |
| Docente y equipo | Evaluar el ciclo de IA y reproducir el proyecto | Spec, TDD, pipeline de seis módulos, arquitectura documentada, CI, Docker y manual vivo | specs/001-validacion-preprocesamiento, docs/tdd, MANUAL_EQUIPO.md, Makefile |

## 1.2 Alcance y fuera de alcance

**Tabla 3. Alcance comprometido y límites explícitos.**

| Dentro del alcance implementado | Fuera del alcance (explícito) |
|---|---|
| Registro de pacientes con cédula única, consentimiento de datos y autorización de correo | Entrenamiento o reentrenamiento del modelo dentro de la aplicación |
| Carga de DICOM, JPEG y PNG con validación de extensión, tamaño y contenido | Integración con HL7/FHIR, PACS o historia clínica institucional |
| Preprocesamiento 512 × 512 con CLAHE y contrato (1, 512, 512, 1) float32 en [0, 1] | Firma electrónica certificada o autenticación de dos factores |
| Inferencia con modelo real opcional y modo demostración etiquetado | Aplicación móvil nativa |
| Grad-CAM sobre conv10_thisone y mapa de referencia cuando no hay explicación real | Analítica avanzada de subgrupos y monitoreo de deriva en producción |
| Panel profesional, portal del paciente y Django Admin | Diagnóstico médico autónomo o uso clínico con pacientes reales sin validación y comité de ética |
| PDF titulado con cédula, versionado, envío autorizado y bitácora por estudio | API REST pública con Swagger; la aplicación es server-side con vistas y plantillas Django |
| Interfaz mobile-first con temas claro, oscuro y sistema | Experimentos con MLflow o despliegue en un Droplet; el proyecto usa Railway |

Fuente: CONSTITUTION.md (secciones 1 y 2), MANUAL_EQUIPO.md y README.md.

## 1.3 Estado verificado: implementado, pendiente y limitaciones

**Tabla 4. Clasificación honesta del estado al corte.**

| Elemento | Estado | Evidencia o nota |
|---|---|---|
| Autenticación, roles doctor, patient y admin | Implementado y verificado | src/accounts/, pruebas de test_accounts.py y test_flow.py |
| Registro de pacientes y consentimientos | Implementado y verificado | PatientForm exige consent_data y correo si consent_email; 37 pruebas en test_patients.py |
| Carga DICOM, JPEG y PNG | Implementado y verificado | src/ml/read_img.py; 66 pruebas en test_ml.py |
| Inferencia real en producción | Verificado en salud y documentado | /salud/ devuelve model_available true y demo_mode false; docs/modelo.md describe pruebas de humo con conv_MLP_84.h5 |
| Modo demostración determinista | Implementado y verificado | DemoPredictor en src/ml/integrator.py; avisos visibles en interfaz y PDF |
| Grad-CAM y mapa de referencia | Implementado y verificado con pruebas de humo | make_gradcam_heatmap en src/ml/grad_cam.py; capa conv10_thisone; fallback saliency_heatmap |
| PDF versionado con nombre cedula.pdf | Implementado y verificado | src/reports/pdf.py, generate_report y ClinicalReport.unique(study, version) |
| Correo con consentimiento y registro | Implementado con backend de consola y pruebas | EmailDelivery y StudyEvent; envío SMTP real pendiente de configurar en Railway |
| Bitácora y control de acceso | Implementado y verificado | StudyEvent con 9 tipos; acceso denegado registrado; pruebas de permisos en test_studies.py |
| Despliegue Railway desde main | Verificado externamente | HTTP 200 en inicio y /salud/; railway.json y README documentan la conexión con GitHub |
| CI de main | En rojo al corte por causa identificada | RemovedInDjango2028Warning por EMAIL_TIMEOUT con Django 6.1.4; este PR agrega filtro específico y lo documenta |
| Migración a MAILERS | Pendiente | Django 6.1 deprecó EMAIL_*; migrar antes de Django 2028 |
| SMTP real y dominio verificado | Pendiente | MANUAL_EQUIPO.md lo marca pendiente; la interfaz etiqueta el correo simulado |
| Protección de main y PRs de mejora | Pendiente | CONSTITUTION.md roadmap; los PR #3 a #7 ya se fusionaron, pero la protección de rama no está verificada |
| Model Card con métricas | Pendiente | docs/modelo.md deja fuente de datos, métricas globales, subgrupos y sesgos como pendientes |
| Validación clínica y comité de ética | Fuera de alcance actual | Aviso educativo permanente; no se usan datos reales |
| Accesibilidad con personas y lectores de pantalla | Pendiente | Hay base técnica (foco, skip link, temas, escala de texto, reduced motion), falta prueba con usuarios |
| Rollback documentado y probado | Pendiente | No hay RUNBOOK.md; el procedimiento se propone en la sección 9.4 |
| Costos de Railway | Pendiente | No hay facturación ni presupuesto verificable dentro del repositorio |

# 2. Servicios y tecnologías usados

## 2.1 Aplicación y runtime

**Tabla 5. Stack de aplicación y evidencia.**

| Tecnología | Uso concreto | Evidencia |
|---|---|---|
| Python 3.13 | Runtime; la suite corre sobre 3.13.18 en el entorno verificado | pyproject.toml, .python-version, Dockerfile |
| uv y uv.lock | Gestión de entorno, dependencias y lock reproducible | pyproject.toml, uv.lock, Makefile |
| Django | Framework web server-side, ORM, migraciones, admin y seguridad | src/config/settings.py, src/*/views.py, templates/ |
| Plantillas Django y HTML semántico | 23 plantillas con roles, formularios y estados vacíos | templates/ |
| CSS y JavaScript propios | Diseño mobile-first, temas claro/oscuro/sistema, escala de texto y cierre accesible de menús | static/css/app.css, static/js/app.js |
| Atkinson Hyperlegible | Tipografía de interfaz orientada a legibilidad | static/fonts/ |
| WhiteNoise | Servicio de estáticos en producción con almacenamiento comprimido | settings.py, requirements |
| Gunicorn | Servidor WSGI en Docker y Railway | scripts/start.sh, Dockerfile |
| PostgreSQL 17 | Base de datos relacional única | docker-compose.yml, .github/workflows/ci.yml, settings.py |
| psycopg | Driver de PostgreSQL | pyproject.toml |
| ReportLab | Generación del PDF clínico en servidor | src/reports/pdf.py |
| NumPy, OpenCV headless, pydicom y Pillow | Lectura, normalización, preprocesamiento y exportación PNG | src/ml/read_img.py, src/ml/preprocess_img.py, src/ml/grad_cam.py |

Nota de versión: el PR #7 de Dependabot actualizó uv.lock a Django 6.1.4; README.md y
CONSTITUTION.md todavía describen Django 5.2 LTS. Es una desactualización documental detectada,
no un cambio de arquitectura. El entorno base de pruebas no instala TensorFlow y por eso omite un
caso; el contenedor sí instala el extra ml.

## 2.2 Datos, imágenes e inteligencia artificial

**Tabla 6. Componentes de datos e IA.**

| Componente | Papel | Evidencia |
|---|---|---|
| conv_MLP_84.h5 | Modelo heredado del curso; 112 MB; SHA-256 local d9548ff6fd2c… | docs/modelo.md, artifacts/model/ (ignorado por Git) |
| TensorFlow 2.22 / Keras 3.16 | Extra opcional ml para cargar el modelo y calcular Grad-CAM | pyproject.toml ([project.optional-dependencies] ml), Dockerfile |
| Grad-CAM | Explicabilidad sobre la capa conv10_thisone | src/ml/grad_cam.py, docs/modelo.md |
| Mapa de referencia | Alternativa honesta cuando no hay Grad-CAM o pesos | saliency_heatmap en src/ml/grad_cam.py |
| DemoPredictor | Heurística determinista para probar el flujo sin pesos | src/ml/integrator.py, seed_demo.py |
| Almacenamiento privado | Radiografías, mapas y PDF en MEDIA_ROOT o volumen /app/data/media | src/config/settings.py, README.md |
| PostgreSQL | Metadatos, versiones, auditoría, consentimientos y entregas | modelos y migraciones de accounts, patients, studies y reports |

## 2.3 Infraestructura, CI/CD y nube

**Tabla 7. Infraestructura y automatización.**

| Servicio o tecnología | Uso en el proyecto | Evidencia |
|---|---|---|
| Dockerfile | Imagen python:3.13-slim con uv 0.13, dependencias con extra ml y collectstatic en build | Dockerfile |
| Docker Compose | PostgreSQL 17 alpine y web local en puerto 8765 con volúmenes | docker-compose.yml |
| Railway | Construye desde GitHub main con Dockerfile, healthcheck /salud/, reinicio ON_FAILURE y volumen /app/data | railway.json, docs/publicacion.md, README.md |
| GitHub Actions | Workflows Calidad y pruebas, Manual del equipo, Eliminar rama fusionada y Labels | .github/workflows/ |
| Dependabot | Actualizaciones de dependencias y acciones; PRs #2 a #8 | .github/dependabot.yml, historial de PRs |
| GitHub CLI y plantillas | Flujo de PR, squash and merge, borrado de rama y revisión | docs/publicacion.md, Makefile (pr-merge), .github/pull_request_template.md |
| Correo SMTP o consola | Backend configurable por entorno; en desarrollo y pruebas se simula | src/config/settings.py, src/reports/services.py |

## 2.4 Calidad, herramientas de agentes y documentación

**Tabla 8. Herramientas de calidad, documentación y trabajo asistido.**

| Herramienta | Uso | Evidencia |
|---|---|---|
| pytest, pytest-django y pytest-cov | 294 casos AAA, cobertura y filtro de warnings | pyproject.toml, tests/ |
| Ruff | Lint y formato con longitud 100 y comillas dobles | pyproject.toml, Makefile |
| ty | Verificación de tipos con reglas de Django documentadas | pyproject.toml, CONSTITUTION.md |
| pre-commit | Higiene de archivos, Ruff y uv-lock | .pre-commit-config.yaml |
| Spec 001 y TDD | Requisitos, criterios de aceptación y ciclo rojo → verde → refactor | specs/001-validacion-preprocesamiento/, docs/tdd/ |
| OpenCode y MCP Engram | Sesión de desarrollo asistido y memoria técnica persistente del proyecto | .opencode/opencode.json, docs/engram/ |
| Skill radiografia-segura y SkillSpector | Reglas de validación del pipeline auditadas como SAFE | .opencode/skills/radiografia-segura/SKILL.md, docs/auditorias/ |
| Documentación viva | Constitución, manual del equipo, arquitectura, modelo, publicación y comandos | CONSTITUTION.md, MANUAL_EQUIPO.md, docs/ |

## 2.5 Qué no se usó o no aplica

- No se usó Hugging Face, FastAPI, Pydantic, MLflow, Streamlit, Radar de Relación ni proxy NPS:
  corresponden a otro proyecto del curso (EmoScope) y no existen como dependencias ni módulos aquí.
- No hay API REST ni Swagger/OpenAPI: las rutas son vistas y plantillas Django server-side.
- No hay Droplet, Caddy ni Resend: el despliegue verificado es Railway con SMTP configurable.
- No hay base NoSQL ni LLM generativo en el producto.
- No hay envío SMTP real configurado en producción; el backend de consola está etiquetado como
  simulado y las pruebas usan el backend en memoria.

# 3. Explicación del repositorio

## 3.1 Estructura

```text
UAO-Neumonia/
├── manage.py · pyproject.toml · uv.lock · .python-version
├── Makefile · Dockerfile · docker-compose.yml · railway.json
├── README.md · CONSTITUTION.md · MANUAL_EQUIPO.md · CONTRIBUTING.md · LICENSE
├── src/
│   ├── config/      # settings, urls, wsgi, asgi y settings_test
│   ├── core/        # portada, panel, salud, middleware, mixins y comandos
│   ├── accounts/    # User con rol, backend por correo y vistas de cuenta
│   ├── patients/    # Patient, consentimientos, expediente y portal
│   ├── studies/     # Study, StudyEvent, servicios y vistas de carga
│   ├── reports/     # ClinicalReport, EmailDelivery, PDF y correo
│   └── ml/          # read_img, preprocess_img, load_model, grad_cam, integrator, ui
├── templates/       # 23 plantillas (core, accounts, patients, studies, reports)
├── static/          # app.css, app.js y fuentes Atkinson Hyperlegible
├── tests/           # 9 archivos y 294 casos pytest
├── scripts/         # start.sh y generadores del informe
├── specs/           # especificación 001 con criterios de aceptación
├── docs/            # arquitectura, modelo, TDD, auditoría, engram, legacy, figuras
├── .opencode/       # MCP Engram, permisos y skill radiografia-segura
└── .github/         # workflows, plantillas de issue y PR, labels y Dependabot
```

El repositorio tiene 155 archivos versionados y 30 commits en main al corte; este PR añade el
informe, sus figuras y los scripts de generación. El código funcional se organiza por dominio y
mantiene una separación explícita entre el pipeline de imágenes y el acceso a base de datos.

## 3.2 Módulos y responsabilidades

**Tabla 9. Aplicaciones y módulos clave.**

| Módulo | Responsabilidad | No hace | Archivos representativos |
|---|---|---|---|
| src/core | Portada, panel, cómo funciona, privacidad, salud, middleware y comandos | Inferencia | views.py, middleware.py, mixins.py, management/commands/ |
| src/accounts | Usuario con roles doctor, patient y admin; login por usuario o correo | Datos clínicos | models.py, backends.py, forms.py, views.py |
| src/patients | Paciente, consentimientos, expediente y portal del paciente | PDF | models.py, forms.py, views.py |
| src/studies | Estudio, carga, orquestación transaccional, bitácora y archivos privados | Renderizar PDF | models.py, services.py, views.py |
| src/reports | PDF versionado, correo con consentimiento y registro de entregas | Leer imágenes crudas | models.py, services.py, pdf.py, views.py |
| src/ml | Lectura, preprocesamiento, carga del modelo, Grad-CAM, integración y presentación | Acceso a base de datos | read_img.py, preprocess_img.py, load_model.py, grad_cam.py, integrator.py, ui.py |
| src/config | Settings, URLs raíz, WSGI/ASGI y configuración de pruebas | Lógica de negocio | settings.py, urls.py, settings_test.py |

## 3.3 Modelo de datos y trazabilidad

![Modelo de datos y trazabilidad](figures/informe/diagrama_modelo_datos.jpg)

**Figura 1. Modelo de datos: relaciones, claves y estados principales.**

El modelo relacional tiene seis entidades centrales. User extiende AbstractUser con rol, cédula,
profesión y registro profesional; Patient guarda la cédula única, los consentimientos y el vínculo
opcional con una cuenta de portal; Study usa UUID como clave primaria, referencia al paciente y al
profesional, y conserva la imagen original, el mapa de calor, la huella SHA-256, la predicción, la
probabilidad, la versión del modelo, el modo de inferencia, el tiempo de inferencia, la revisión
profesional y el estado (draft, processed, published o archived). StudyEvent es la bitácora de solo
escritura desde la aplicación: registra creación, inferencia, consulta, publicación, generación de
informe, descarga, reimpresión, correo y acceso denegado, con responsable, detalle JSON, IP y agente
de usuario. ClinicalReport versiona los PDF con una restricción única por estudio y versión, y
EmailDelivery registra cada intento de envío con estado pending, sent, simulated o failed.

Invariantes verificables en el código: la cédula se normaliza y valida entre 5 y 15 dígitos; el
paciente solo puede ver estudios publicados de su propia cédula; los nombres internos de archivos
usan UUID y versión; la descarga usa el nombre cedula.pdf; los informes anteriores nunca se
sobrescriben; los eventos y las entregas conservan fecha y responsable.

## 3.4 Código legado y decisiones de arquitectura

El código original se conserva en docs/legacy/detector_neumonia.py solo como referencia histórica.
docs/legacy/README.md documenta siete fallos: uso de tf sin importarlo y de model_fun sin definir,
selector JPEG que envía todo a read_dicom_file, función read_jpg_file nunca usada, dependencia de
tkcap y capturas de pantalla para el PDF, CSV sin versión ni auditoría, ausencia de pruebas y uso
de pip y requirements.txt. La versión web corrige esos puntos con módulos separados y pruebas.

**Tabla 10. Decisiones de arquitectura registradas.**

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| Django server-side | SPA más API | Menos superficie, plantillas accesibles y entrega más rápida |
| PostgreSQL como única base | SQLite | Requisito del curso, integridad y despliegue en Railway |
| Seis módulos en src/ml | Un solo archivo de inferencia | Separación de responsabilidades y evaluación del curso |
| Predictor demostración etiquetado | Resultados aleatorios sin aviso | Permite probar el flujo sin inventar resultados clínicos |
| TensorFlow como extra opcional | Dependencia obligatoria | Instalación y CI livianas; el contenedor sí instala el extra ml |
| PDF con ReportLab en servidor | Captura de pantalla | Documento real, titulado y versionado |
| Medios privados por vistas autenticadas | Exponer MEDIA_URL | Privacidad de radiografías e informes |
| Informes versionados | Sobrescribir el PDF | Reimpresión y auditoría sin perder versiones |
| Correo con consentimiento y registro | Envío directo sin rastro | Privacidad y trazabilidad de cada intento |

Fuente: docs/arquitectura.md y CONSTITUTION.md (historial de decisiones técnicas).

# 4. Arquitectura y flujos

## 4.1 Vista general

![Arquitectura general de UAO Neumonía](figures/informe/diagrama_arquitectura.jpg)

**Figura 2. Arquitectura general: Django, pipeline de imágenes, PostgreSQL, almacenamiento privado y servicios externos.**

La petición entra por HTTPS a Gunicorn, que sirve la aplicación Django. El middleware
RequestAuditMiddleware asigna un X-Request-ID, añade cabeceras defensivas y registra método, ruta,
estado y duración en milisegundos. Las vistas delegan la lógica de negocio en servicios
transaccionales (create_study, process_study, publish_study, generate_report y send_report_email).
El pipeline de imágenes no conoce la base de datos: recibe arreglos, devuelve Prediction y mapas;
la capa de servicios decide qué persistir. PostgreSQL guarda metadatos y auditoría; el sistema de
archivos privado guarda originales, mapas y PDF; el correo sale por SMTP o por consola según
configuración.

## 4.2 Flujo de carga, inferencia y publicación

![Flujo de carga, inferencia y publicación](figures/informe/diagrama_flujo_inferencia.jpg)

**Figura 3. Flujo de un estudio desde la subida validada hasta la publicación y el PDF versionado.**

1. validate_upload verifica extensión permitida (.dcm, .dicom, .jpg, .jpeg, .png), tamaño distinto
   de cero y límite de 15 MB (ML_MAX_UPLOAD_BYTES).
2. create_study guarda un Study en estado draft con la imagen en una ruta privada, registra el
   evento created y llama a process_study dentro de una transacción atómica.
3. read_image detecta DICOM con pydicom (incluye MONOCHROME1 y multifotograma) o JPEG/PNG con
   OpenCV y normaliza a RGB uint8; calcula la huella SHA-256 del archivo.
4. preprocess_image valida finitud y forma, redimensiona a 512 × 512, convierte a gris, aplica CLAHE
   con clipLimit 2.0 y tileGridSize (4, 4), normaliza a float32 en [0, 1] y devuelve un lote de forma
   (1, 512, 512, 1).
5. get_predictor elige DemoPredictor si ML_DEMO_MODE es verdadero o TensorFlowPredictor si hay pesos
   y TensorFlow. Las clases se mapean en el orden bacterial, normal, viral.
6. grad_cam intenta Grad-CAM real en conv10_thisone; si falla, usa un mapa de referencia de
   saliencia y deja un warning explícito.
7. process_study guarda el overlay PNG, actualiza el Study a processed con clase, probabilidad,
   versión, modo y tiempo, y registra el evento processed.
8. publish_study exige impresión diagnóstica y recomendaciones con longitudes mínimas; cambia a
   published y registra el evento con la IP y el agente de usuario. Después se genera el PDF y se
   registra la versión.

## 4.3 Seguridad, privacidad y control de acceso

- Las radiografías, los mapas y los PDF no se sirven por MEDIA_URL; se sirven por study_file,
  report_download y _visible_report tras comprobar sesión, rol y propiedad.
- El paciente solo puede ver estudios publicados de su propio Patient; cualquier intento denegado
  se registra como StudyEvent.ACCESS_DENIED.
- El envío de correo exige Patient.email y consent_email; el formulario de confirmación es
  obligatorio.
- En producción, settings.py exige SECRET_KEY distinta de la de desarrollo y ALLOWED_HOSTS
  configurados; activa cookies seguras, redirección SSL, HSTS de un año con subdominios, nosniff,
  X-Frame-Options DENY y SECURE_PROXY_SSL_HEADER para el proxy de Railway.
- make deploy-check con DEBUG=False solo reporta el aviso security.W021 por no activar
  SECURE_HSTS_PRELOAD (decisión conservadora documentada aquí como limitación).
- El repositorio ignora .env, media/, artifacts/, *.h5 y *.log; .env.example solo contiene
  marcadores. Este informe no incluye secretos, contraseñas ni correos reales.

## 4.4 CI/CD y rollback

![CI/CD y despliegue en Railway](figures/informe/diagrama_cicd.jpg)

**Figura 4. Pipeline de integración, construcción y despliegue, con el estado verificado al corte.**

Cada push a main y cada pull request ejecutan Calidad y pruebas con PostgreSQL 17 de servicio:
uv sync --frozen, ruff check, ruff format --check, ty check src, pytest -q y manage.py check. El
workflow Manual del equipo falla si un PR toca src/, templates/, static/, Dockerfile, railway.json,
Makefile, pyproject.toml o .github/workflows/ sin actualizar MANUAL_EQUIPO.md. El workflow Eliminar
rama fusionada borra la rama head después de un squash and merge, y Labels sincroniza etiquetas.
Dependabot abrió los PR #1 a #8: #1 y #2 se cerraron sin fusionar, #3 a #7 se fusionaron y #8 quedó
cerrado. Los PR #4 a #7 actualizaron acciones y Django a 6.1.4; el CI de main falló desde entonces
por el aviso de deprecación de EMAIL_TIMEOUT, que pytest convierte en error.

Railway construye la imagen con el Dockerfile cuando hay cambios en main. El contenedor ejecuta
migrate --noinput, collectstatic --noinput y Gunicorn con tres workers por defecto, timeout de 120
segundos y logs de acceso y error a stdout/stderr. El healthcheck es /salud/ con 120 segundos de
espera, reinicio ON_FAILURE y hasta cinco reintentos. El procedimiento de rollback se describe en
la sección 9.4; no está ensayado en producción.

# 5. Explicación profunda del código clave (Django + Grad-CAM)

Esta sección explica las piezas que sostienen el producto: el dominio Django con servicios
transaccionales, el pipeline de imágenes y la explicabilidad. Los fragmentos son reales y se
citan de forma representativa; no se copian archivos completos.

## 5.1 Configuración, URLs y middleware

src/config/settings.py define la base PostgreSQL con DATABASE_URL, el modelo de usuario propio, el
backend de autenticación por correo, la configuración de medios privados, los parámetros de
inferencia y los endurecimientos de producción. Las variables más relevantes para el pipeline son:

```python
ML_MODEL_PATH = Path(
    env("ML_MODEL_PATH", default=str(BASE_DIR / "artifacts" / "model" / "conv_MLP_84.h5"))
)
ML_DEMO_MODE = env("ML_DEMO_MODE")
ML_MAX_UPLOAD_BYTES = env.int("ML_MAX_UPLOAD_BYTES", default=15 * 1024 * 1024)
ML_ALLOWED_EXTENSIONS = [".dcm", ".dicom", ".jpg", ".jpeg", ".png"]
```

src/config/urls.py publica las rutas de core, cuenta, pacientes, estudios, informes y admin. No
existe una ruta para MEDIA_URL: cada archivo pasa por una vista. El middleware de auditoría añade
un identificador de correlación y cabeceras sin depender de paquetes externos:

```python
request.correlation_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
started = time.monotonic()
response = self.get_response(request)
response.headers.setdefault("X-Request-ID", request.correlation_id)
response.headers.setdefault("Referrer-Policy", "same-origin")
response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
if response.get("Content-Type", "").startswith("text/html"):
    response.headers.setdefault("Cache-Control", "no-store")
```

Los decoradores doctor_required y patient_required de src/core/mixins.py redirigen a login si no hay
sesión y elevan PermissionDenied si el rol no corresponde. Además, Study.can_be_viewed_by refuerza
la regla a nivel de modelo para las descargas y vistas de detalle.

## 5.2 Dominio y persistencia

Study es la entidad central. Su clave primaria es un UUID, su estado por defecto es draft y su
método can_be_viewed_by concentra la regla de visibilidad:

```python
def can_be_viewed_by(self, user) -> bool:
    if not user.is_authenticated:
        return False
    if user.is_doctor:
        return True
    return (
        user.is_patient
        and hasattr(user, "patient_profile")
        and user.patient_profile.pk == self.patient_id
        and self.is_published
    )
```

ClinicalReport añade una restricción de unicidad por estudio y versión, guarda el SHA-256 del PDF y
expone download_filename con la cédula. PatientForm obliga a marcar consent_data y exige correo si
se autoriza consent_email; PublishStudyForm exige al menos 20 caracteres en la impresión y 15 en las
recomendaciones. Patient.save normaliza cédula, nombres y correo; la migración de accounts y
patients mantiene las restricciones e índices.

## 5.3 Servicios transaccionales y bitácora

src/studies/services.py separa las reglas de negocio de las vistas. create_study valida el archivo,
guarda el borrador, registra el evento created y llama a process_study; si el preprocesamiento
falla, el estudio queda en borrador con la nota de error y sin predicción:

```python
@transaction.atomic
def create_study(*, patient, user, uploaded_file, study_date=None) -> Study:
    validate_upload(uploaded_file)
    study = Study(
        patient=patient,
        created_by=user,
        study_date=study_date or timezone.localdate(),
        original_image=uploaded_file,
        status=Study.Status.DRAFT,
    )
    study.save()
    record_event(
        study, StudyEvent.Kind.CREATED, actor=user, detail={"filename": uploaded_file.name}
    )
    try:
        process_study(study, user)
    except (ImageReadError, StudyError, OSError, ModelUnavailable, PreprocessError) as exc:
        logger.warning("Estudio %s sin procesar: %s", study.pk, exc)
        study.notes = f"Error de procesamiento: {exc}"[:2000]
        study.save(update_fields=["notes"])
    return study
```

process_study lee la imagen, ejecuta analyze, convierte prediction.overlay a PNG con Pillow, guarda
la huella y los metadatos, y registra el evento processed con modo, versión, etiqueta, probabilidad,
tipo de explicación y warnings. publish_study impide publicar sin predicción o sin textos
obligatorios, actualiza estado, fecha y responsable y registra el evento. record_event captura IP
respetando X-Forwarded-For y recorta el User-Agent a 255 caracteres.

En src/reports/services.py, generate_report exige un estudio publicado, construye el PDF, calcula
la siguiente versión con la última versión registrada, guarda el archivo como
reports/<cedula>/<estudio>/informe-vN.pdf y registra generated o reprinted. send_report_email
verifica correo y consentimiento, crea EmailDelivery, adjunta el PDF con nombre cedula.pdf y
distingue tres desenlaces: error SMTP (failed y ReportError), backend de consola (simulated, sin
afirmar que salió a Internet) o envío real (sent).

## 5.4 Pipeline de imágenes: seis módulos con responsabilidad única

**Tabla 11. Módulos del pipeline de imágenes y contrato.**

| Módulo | Responsabilidad | Funciones y errores clave |
|---|---|---|
| read_img.py | Leer DICOM, JPEG o PNG y normalizar a RGB uint8 con SHA-256 | read_image, read_dicom, read_jpeg, ImageReadError |
| preprocess_img.py | Validar, redimensionar, convertir a gris, aplicar CLAHE y normalizar | _validate_array, preprocess_image, PreprocessError |
| load_model.py | Cargar el .h5 una sola vez con caché y versión por hash | load_model, model_version, ModelInfo, ModelUnavailable |
| grad_cam.py | Calcular Grad-CAM real, mapa de saliencia y overlay | make_gradcam_heatmap, saliency_heatmap, overlay_heatmap, GradCAMError |
| integrator.py | Orquestar lectura, preprocesamiento, predicción y explicación | Prediction, DemoPredictor, TensorFlowPredictor, analyze, get_predictor |
| ui.py | Traducir el resultado a etiquetas y avisos para la interfaz | build_presentation, from_study, mode_label, explanation_label |

### Lectura de imágenes

read_image valida existencia y extensión y deriva a pydicom o a OpenCV. Para DICOM toma el primer
fotograma si hay multifotograma, aplica RescaleSlope y RescaleIntercept, normaliza a RGB uint8 e
invierte la imagen si PhotometricInterpretation es MONOCHROME1. Para JPEG o PNG usa cv2.imread en
color y convierte de BGR a RGB. Lanza ImageReadError con mensajes claros para archivo inexistente,
formato no soportado, DICOM inválido o imagen que no abre.

```python
photometric = str(getattr(dataset, "PhotometricInterpretation", "")).upper()
rgb = _to_uint8_rgb(pixels)
if photometric == "MONOCHROME1":
    rgb = 255 - rgb
return rgb
```

### Preprocesamiento y validación

El contrato de salida es un tensor float32 de forma (1, 512, 512, 1) con valores finitos en [0, 1].
La validación _validate_array se ejecuta antes de tocar OpenCV y rechaza None, arreglos vacíos,
dimensiones no válidas, tipos no numéricos, NaN e infinitos con PreprocessError. Es el cambio de la
spec 001 y la decisión guardada en Engram.

```python
def _validate_array(array) -> np.ndarray:
    if array is None:
        raise PreprocessError("La imagen de entrada es obligatoria.")
    data = np.asarray(array)
    if data.size == 0:
        raise PreprocessError("La imagen está vacía o no tiene dimensiones utilizables.")
    if data.ndim not in (2, 3) or (data.ndim == 3 and data.shape[2] == 0):
        raise PreprocessError("Se esperaba una imagen 2D o RGB de tres canales.")
    if not np.issubdtype(data.dtype, np.number):
        raise PreprocessError("La imagen debe contener valores numéricos.")
    if not np.isfinite(data).all():
        raise PreprocessError("La imagen contiene NaN o infinitos; no se puede preprocesar.")
    return data
```

Después de validar, preprocess_image redimensiona con interpolación lineal, convierte a gris, aplica
CLAHE con clipLimit 2.0 y tileGridSize (4, 4), divide entre 255, recorta a [0, 1], añade el canal y
el lote. display_image produce una versión RGB uint8 para mostrar o guardar sin alterar el tensor
del modelo.

### Carga única del modelo y versión por hash

load_model usa un caché lru_cache de tamaño 2 para no recargar el .h5 en cada petición. Antes de
importar TensorFlow comprueba la existencia del archivo y lanza ModelUnavailable si falta
TensorFlow o los pesos. model_version lee el archivo por bloques de 1 MB y devuelve h5- seguido de
los primeros 12 caracteres del SHA-256, de modo que la versión registrada en cada estudio cambia si
cambia el artefacto.

```python
@lru_cache(maxsize=2)
def _load_cached(path_str: str) -> object:
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    try:
        import tensorflow as tf
    except ImportError as exc:
        raise ModelUnavailable("TensorFlow no está instalado. Ejecuta uv sync --extra ml.") from exc
    model_path = Path(path_str)
    if not model_path.is_file():
        raise ModelUnavailable(
            f"No se encontraron los pesos del modelo en {model_path}. "
            "Descárgalos y define ML_MODEL_PATH."
        )
    try:
        return tf.keras.models.load_model(model_path, compile=False)
    except Exception as exc:
        raise ModelUnavailable(f"El modelo no pudo cargarse: {exc}") from exc
```

### Predictor, clases y fallback honesto

get_predictor decide entre DemoPredictor y TensorFlowPredictor según ML_DEMO_MODE y la existencia de
pesos. DemoPredictor no pretende ser clínico: calcula una distribución determinista con rasgos de
centro, borde y contraste de la imagen, usa softmax y devuelve como explicación un mapa de
referencia (saliency_heatmap). TensorFlowPredictor preprocesa, llama a model.predict, normaliza los
puntajes, elige la clase con mayor probabilidad y trata de calcular Grad-CAM; si GradCAMError
ocurre, cae al mapa de referencia y agrega un warning al resultado.

```python
scores = {label: float(raw[index]) for index, label in enumerate(labels)}
total = sum(max(value, 0.0) for value in scores.values()) or 1.0
scores = {key: round(max(value, 0.0) / total, 6) for key, value in scores.items()}
label = max(scores.items(), key=lambda item: item[1])[0]
try:
    heatmap = make_gradcam_heatmap(batch, model, layer_name=self.layer_name)
    overlay = overlay_heatmap(array, heatmap)
except GradCAMError as exc:
    heatmap = saliency_heatmap(array)
    overlay = overlay_heatmap(array, heatmap)
    warnings = (f"Grad-CAM no disponible ({exc}); se muestra un mapa de referencia.",)
```

La clase Prediction es un dataclass inmutable con etiqueta, probabilidad, scores, heatmap, overlay,
modo, versión, tipo de explicación, tiempo y warnings. label_display traduce bacterial, viral y
normal a Neumonía bacteriana, Neumonía viral y Sin neumonía; explanation_label distingue Grad-CAM
de Mapa de referencia (modo demo). El adaptador ui.py mantiene esa traducción fuera de las vistas.

### Grad-CAM

make_gradcam_heatmap importa TensorFlow de forma diferida, localiza la capa conv10_thisone y
construye un modelo auxiliar con la salida de esa capa y la predicción. Con tf.GradientTape calcula
el gradiente de la clase ganadora respecto a los mapas de activación, promedia los gradientes sobre
las dimensiones espaciales, pondera los canales, aplica ReLU y normaliza el mapa. Si la capa no
existe o TensorFlow no está disponible, lanza GradCAMError con un mensaje que la interfaz muestra.

```python
gradient_model = tf.keras.models.Model(
    inputs=model.inputs[0], outputs=[target_layer.output, model.outputs[0]]
)
with tf.GradientTape() as tape:
    outputs = gradient_model(batch)
    conv_output, predictions = outputs[0], outputs[1]
    if isinstance(predictions, (list, tuple)):
        predictions = predictions[0]
    class_index = tf.argmax(predictions[0])
    class_channel = predictions[:, class_index]

grads = tape.gradient(class_channel, conv_output)
pooled = tf.reduce_mean(grads, axis=(0, 1, 2))
heatmap = tf.reduce_sum(conv_output[0] * pooled, axis=-1)
heatmap = tf.maximum(heatmap, 0)
heatmap = tf.math.divide_no_nan(heatmap, tf.reduce_max(heatmap))
return heatmap.numpy()
```

## 5.5 PDF, correo y trazabilidad

src/reports/pdf.py construye el documento con ReportLab en A4: título Informe clínico, subtítulo con
la cédula, datos del paciente y del estudio, resultado del apoyo diagnóstico, probabilidad, versión
y modo de inferencia, imágenes original y mapa, impresión diagnóstica, recomendaciones, aviso
educativo y pie con la nota “Documento educativo. No constituye diagnóstico médico definitivo.” y
número de página. report_filename devuelve cedula.pdf. Si el estudio está en modo demostración, el
PDF lo indica explícitamente y describe la probabilidad como heurística docente.

El historial de versiones se protege con la restricción unique_report_version_per_study y con el
cálculo de la siguiente versión a partir de la última registrada. Cada reimpresión o generación
produce un SHA-256 distinto y un evento con versión y huella. La descarga registra downloaded si
es la última versión o reprinted si es anterior. El correo adjunta el PDF solo si hay correo y
consentimiento; el backend de consola se marca como simulated. No se incluyen direcciones reales ni
credenciales en este informe.

## 5.6 Validaciones y errores

**Tabla 12. Validaciones principales, comportamiento y pruebas.**

| Validación | Dónde | Comportamiento | Pruebas representativas |
|---|---|---|---|
| Extensión y tamaño de subida | validate_upload, StudyUploadForm | InvalidUpload o error de formulario; no crea estudio | test_studies.py, TestUploadValidation |
| Arreglo vacío, NaN, infinito o no numérico | _validate_array en preprocess_img.py | PreprocessError; create_study deja draft con nota | test_ml.py, test_studies.py |
| DICOM inválido o formato no soportado | read_image, read_dicom | ImageReadError con mensaje | test_ml.py, TestReadImage |
| Capa Grad-CAM ausente o sin TensorFlow | make_gradcam_heatmap | GradCAMError; fallback a mapa de referencia con warning | test_ml.py, TestGradCam |
| Publicación sin impresión o recomendaciones | publish_study, PublishStudyForm | StudyError o error de formulario; no publica | test_studies.py, TestStudyServices |
| Acceso a estudio ajeno o borrador | can_be_viewed_by, _get_visible_study | HTTP 403 y evento access_denied | test_studies.py, TestStudyViews |
| Correo sin consentimiento o sin email | can_email, EmailReportForm | EmailNotAllowed; no crea envío | test_reports.py |
| Fecha de nacimiento futura o falta de consentimiento | PatientForm.clean | Error de validación; no guarda paciente | test_patients.py |

## 5.7 Límites técnicos del código explicado

ty no puede inferir atributos dinámicos de Django sin django-stubs; por eso pyproject.toml ignora
reglas como missing-attribute o invalid-argument-type y el resto del análisis sí se ejecuta. Las
vistas de archivos leen el contenido completo en memoria (FileResponse con ContentFile) después de
autenticar; con el límite de subida de 15 MB es aceptable, pero conviene revisarlo si el tamaño o
la concurrencia crecen. El backend de correo con Django 6.1.4 emite un aviso de deprecación por
EMAIL_TIMEOUT y EMAIL_HOST_USER; la suite lo ignora con un filtro específico y la migración a
MAILERS queda como deuda técnica. El modelo no tiene métricas clínicas en el repositorio y la
explicabilidad no sustituye una validación radiológica.

# 6. Funcionalidades del producto con capturas

Las capturas de producción se tomaron el 16 de diciembre de 2026 desde
https://uao-neumonia-production.up.railway.app/ con un navegador Chromium headless. Las capturas
del panel profesional, el expediente, el estudio, el correo y el portal se tomaron en una base
PostgreSQL local separada (uao_neumonia_informe) creada para este informe y cargada con
python manage.py seed_demo, que genera un paciente y un estudio sintéticos etiquetados como
“Paciente Demostración” y “modo demostración”. No se usaron datos de pacientes reales ni
credenciales de producción. El correo mostrado en la captura es paciente.demo@example.com, un
dominio reservado para ejemplos; la cuenta profesional mostrada es la cuenta docente sintética
Ana Pardo.

## 6.1 Portada pública y acceso

![Portada pública en producción](figures/informe/produccion_inicio.jpg)

**Figura 5. Portada pública en producción (modo claro): propuesta de valor, pasos del expediente y aviso educativo.**

![Portada pública responsive](figures/informe/produccion_responsive.jpg)

**Figura 6. Portada pública en escritorio con modo oscuro y en móvil (390 × 844 px).**

![Cómo funciona en producción](figures/informe/produccion_como_funciona.jpg)

**Figura 7. Página Cómo funciona: recorrido de un estudio, CRISP-DM, ASUM-DM, seis módulos y límites.**

La portada resume el producto en una frase (“Una segunda lectura para cada radiografía”), explica
el carácter educativo y ofrece accesos separados para profesional y paciente. La página Cómo
funciona traduce el pipeline a cinco pasos y declara los límites del proyecto. El modo oscuro se
activa por preferencia del sistema o por el selector de apariencia, y el diseño responde a 390 px
sin desbordamiento horizontal.

## 6.2 Panel profesional y expediente

![Panel del profesional](figures/informe/panel_profesional.jpg)

**Figura 8. Panel del profesional con métricas, estudios recientes y últimos movimientos de la bitácora.**

![Expediente del paciente](figures/informe/expediente.jpg)

**Figura 9. Expediente del paciente: resumen, consentimientos, contacto, estudios y acceso al portal.**

El panel muestra conteos de pacientes, estudios, informes publicados y pendientes, además de los
últimos estudios y eventos. En modo demostración aparece un aviso visible. El expediente concentra
los datos del paciente, el estado de los consentimientos de datos y correo, la tabla de estudios y
la creación del acceso al portal. La búsqueda y la paginación están implementadas en las vistas.

## 6.3 Carga de estudio, resultado y Grad-CAM

![Nuevo estudio](figures/informe/nuevo_estudio.jpg)

**Figura 10. Formulario de nuevo estudio con paciente preseleccionado, formatos aceptados y aviso de modo demostración.**

![Detalle de estudio](figures/informe/estudio_detalle.jpg)

**Figura 11. Detalle de un estudio publicado: imágenes, resultado, revisión profesional, versiones y trazabilidad.**

El formulario de estudio acepta DICOM, JPEG y PNG de hasta 15 MB y advierte qué ocurre al procesar.
El detalle presenta la radiografía original y el mapa de calor; en modo demostración el mapa se
etiqueta “Mapa de referencia (modo demo)” y nunca “Grad-CAM”. Debajo aparecen clase, probabilidad,
versión del modelo, tiempo de inferencia, impresión y recomendaciones. La columna de trazabilidad
lista los eventos con fecha y responsable, y la sección de versiones permite descargar o enviar cada
PDF. En un entorno con el modelo real y ML_DEMO_MODE=False, el mismo flujo muestra “Modelo
entrenado” y “Grad-CAM”, según docs/modelo.md y la configuración de producción verificada en /salud/.

## 6.4 Informe PDF versionado y correo

![Envío de informe por correo](figures/informe/informe_correo.jpg)

**Figura 12. Formulario de envío del informe: destinatario, confirmación de autorización, aviso de correo simulado y resumen de la versión.**

El PDF se genera en el servidor con ReportLab, se titula con la cédula y se versiona. La pantalla de
correo muestra el destinatario registrado, exige confirmar que el paciente autorizó el envío y
avisa cuando el backend es de consola: “Modo desarrollo: el correo no se envía”. El resumen muestra
versión, huella, fecha de generación y fecha de envío. Cada intento queda en EmailDelivery y en la
bitácora del estudio.

## 6.5 Portal del paciente

![Portal del paciente](figures/informe/portal_paciente.jpg)

**Figura 13. Portal del paciente: mi historial con estudios publicados, resultados, recomendaciones y descarga del PDF.**

El paciente accede con la cuenta que crea el profesional desde el expediente. Ve solo estudios
publicados de su cédula, con resultado, impresión del profesional, recomendaciones, imágenes y
descarga del PDF. La barra superior ofrece Mi historial, Mis datos, Mi cuenta y Salir. La sección
incluye un aviso para interpretar el resultado y buscar atención médica ante síntomas.

## 6.6 Administración

Django Admin está habilitado en /admin/ y registra User, Patient, Study, StudyEvent, ClinicalReport
y EmailDelivery. Los campos de auditoría como fechas, huellas, actor, IP y agente de usuario son de
solo lectura en el admin. Los permisos de negocio no dependen solo del admin: cada vista y descarga
valida el rol y la propiedad.

## 6.7 Salud y operación pública

![Verificación del servicio de salud](figures/informe/salud.jpg)

**Figura 14. Respuesta real de /salud/ el 16 de diciembre de 2026: HTTP 200, base de datos y modelo disponibles, modo demostración desactivado.**

La vista health de src/core/views.py ejecuta SELECT 1 contra la base de datos y devuelve JSON con
status, database, demo_mode, model_available y version; responde 503 si la base falla. La captura
muestra la respuesta real del servicio público, con model_available true y demo_mode false, lo que
confirma que el volumen del modelo está montado en producción y que el despliegue no está usando
la heurística de demostración.

# 7. Skills, herramientas de agentes, MCP y competencias técnicas

El proyecto se construyó con una sesión de OpenCode y dejó evidencia versionada de varias prácticas
de trabajo asistido por agentes. La configuración .opencode/opencode.json declara el servidor MCP de
Engram, permite comandos shell de lectura, pruebas y Ruff, pide confirmación para git push y bloquea
git push --force, git reset --hard, rm -rf y sudo.

Engram se usó para guardar la decisión de validación del preprocesamiento como memoria #1 del
proyecto uao-neumonia. La evidencia docs/engram/2026-12-07-validacion-preprocesamiento.md incluye el
comando de guardado, el de búsqueda y la configuración MCP. La skill radiografia-segura vive en
.opencode/skills/radiografia-segura/SKILL.md y fue auditada con SkillSpector 2.13.9 sin LLM: riesgo
0, severidad LOW, recomendación SAFE, 0 hallazgos, sin scripts ejecutables y cobertura de análisis
del 100 %. El reporte JSON y su resumen están en docs/auditorias/.

**Tabla 13. Skills, herramientas y competencias aplicadas con evidencia.**

| Herramienta, skill o práctica | Aporte concreto | Evidencia en el repositorio |
|---|---|---|
| Convenciones de jan-project-standard | Estructura src-layout, uv y uv.lock, Ruff, pre-commit, Makefile, pytest, CONSTITUTION, Conventional Commits, gobierno GitHub | pyproject.toml, Makefile, CONSTITUTION.md, .github/, docs/publicacion.md |
| Diseño frontend y accesibilidad | Interfaz mobile-first, Atkinson Hyperlegible, temas claro/oscuro/sistema, foco visible, skip link, escala de texto, prefers-reduced-motion y prefers-contrast | static/css/app.css, static/js/app.js, templates/base.html |
| Spec-driven development | Especificación 001 con requisitos RF-1 a RF-5 y criterios AC-1 a AC-6 antes de implementar | specs/001-validacion-preprocesamiento/spec.md, plan.md, tasks.md |
| TDD | Línea base de 289 pruebas, rojo con 3 fallas, verde y refactor hasta 294 casos | docs/tdd/2026-12-07-validacion-preprocesamiento.md |
| MCP Engram | Memoria persistente de decisiones técnicas y comandos de recuperación | .opencode/opencode.json, docs/engram/ |
| Skill radiografia-segura y SkillSpector | Reglas de validación de radiografías y auditoría SAFE antes de confiar en la skill | .opencode/skills/radiografia-segura/SKILL.md, docs/auditorias/ |
| OpenCode | Sesión de desarrollo, permisos explícitos y flujo de comandos verificables | .opencode/opencode.json, MANUAL_EQUIPO.md (sección 18) |
| Gobierno de repositorio | Plantilla de PR, issues, labels, Dependabot, workflow de manual y borrado de rama | .github/, docs/publicacion.md, Makefile |
| Documentación técnica | README, constitución, manual vivo, arquitectura, modelo, publicación, TDD, auditoría y este informe | README.md, CONSTITUTION.md, MANUAL_EQUIPO.md, docs/ |
| Competencias técnicas | Backend Django, modelado relacional y migraciones, visión por computador, Grad-CAM, seguridad y privacidad, pruebas, Docker, CI/CD, redacción técnica | src/, tests/, Dockerfile, railway.json, .github/workflows/ |

No se encontró evidencia versionada de uso de otros MCP (Context7, MDN, Firecrawl o Hex) dentro de
este repositorio; la integración declarada y documentada aquí es Engram. Las skills de diseño se
evidencian por sus resultados en la interfaz y en las convenciones del repositorio, no por un
archivo de configuración adicional.

# 8. Pruebas unitarias y calidad

## 8.1 Resumen verificado

**Tabla 14. Resultados de calidad obtenidos en el entorno local del informe.**

| Verificación | Resultado | Comando o evidencia |
|---|---|---|
| Casos recolectados | 294 | uv run pytest --collect-only -q |
| Resultado en entorno base sin extra ml | 293 passed, 1 skipped | uv run pytest -q |
| Caso omitido | tests/test_ml.py::TestGradCam::test_missing_layer (importorskip tensorflow) | pytest -rs |
| Cobertura de código | 89 % (1471 de 1647 sentencias; 176 no cubiertas) | uv run pytest --cov=src --cov-report=term-missing |
| Lint | All checks passed! | uv run ruff check . |
| Formato | 91 files already formatted | uv run ruff format --check . |
| Tipos | All checks passed! | uv run ty check src |
| Django check | System check identified no issues | uv run python manage.py check |
| Deploy check | 1 aviso: security.W021 SECURE_HSTS_PRELOAD no activado | make deploy-check |
| CI de main al corte | En rojo por RemovedInDjango2028Warning (EMAIL_TIMEOUT) con Django 6.1.4 | gh run list y logs del run 48236924010 |
| Corrección propuesta en este PR | Filtro específico en filterwarnings; suite local en verde | pyproject.toml, sección 8.5 |

La suite usa pytest con filterwarnings = error para que un warning no controlado no pase
desapercibido. La omisión de test_missing_layer ocurre porque el entorno base no instala TensorFlow
(extra ml); el TDD documenta 294 pruebas en verde cuando el extra está instalado. El informe reporta
de forma transparente el resultado del entorno base y no infla el conteo.

## 8.2 Distribución de pruebas por archivo

**Tabla 15. Casos de prueba por archivo y foco principal.**

| Archivo | Casos | Foco principal |
|---|---:|---|
| tests/test_ml.py | 66 | Lectura DICOM/JPEG/PNG, preprocesamiento, Grad-CAM, integradores, UI y errores |
| tests/test_studies.py | 55 | Modelo Study, StudyEvent, validaciones de subida, servicios, formularios, permisos y vistas |
| tests/test_reports.py | 48 | ClinicalReport, EmailDelivery, PDF con pypdf, envío, descargas y correo |
| tests/test_accounts.py | 41 | Registro, roles, login por correo o usuario, perfil y cambio de contraseña |
| tests/test_patients.py | 37 | Patient, consentimientos, expediente, búsqueda, portal y acceso |
| tests/test_core.py | 24 | Portada, panel, salud, errores 403/404/500, middleware y contexto |
| tests/test_flow.py | 14 | Flujo clínico completo: registro, carga, publicación, PDF, correo y portal |
| tests/test_commands.py | 6 | seed_demo, model_status y email_test |
| tests/test_manual.py | 3 | Coherencia del manual del equipo y su registro de cambios |
| Total | 294 | Cobertura de dominio, pipeline, seguridad, PDF y comandos |

## 8.3 Cobertura por módulo

**Tabla 16. Cobertura de sentencias por módulo de src/ (configuración de coverage de pyproject.toml).**

| Módulo | Sentencias cubiertas | Sentencias totales | Cobertura | Observación |
|---|---:|---:|---:|---|
| accounts | 137 | 137 | 100.0 % | Modelos, formularios, vistas y backend |
| patients | 159 | 162 | 98.1 % | Modelo, formularios, expediente y portal |
| reports | 338 | 345 | 98.0 % | Modelo, PDF, servicios, vistas y correo |
| studies | 342 | 355 | 96.3 % | Modelo, servicios, formularios y vistas |
| ml | 321 | 385 | 83.4 % | Ramas reales de Grad-CAM y carga TensorFlow dependen del extra ml |
| core | 174 | 263 | 66.2 % | Incluye comandos email_test (29) y model_status (52) no ejercitados en la suite |
| Total | 1471 | 1647 | 89.0 % | 36 archivos con cobertura completa; migraciones, tests y config excluidos |

## 8.4 Ejemplos de pruebas AAA

Las pruebas siguen Arrange, Act, Assert. Estos fragmentos reales muestran el estilo:

```python
def test_rejects_nan(self):
    image = np.full((32, 32), np.nan, dtype=np.float32)
    with pytest.raises(PreprocessError, match="finit"):
        preprocess_image(image)
```

```python
def test_publish_generate_and_deliver(self, doctor_client, study):
    response = doctor_client.post(
        reverse("studies:publish", args=[study.pk]),
        {
            "professional_impression": "Consolidación basal derecha compatible con proceso infeccioso.",
            "recommendations": "Iniciar valoración por neumología y control radiológico.",
        },
    )
    assert response.status_code == 302
    study.refresh_from_db()
    assert study.is_published

    response = doctor_client.post(reverse("reports:generate", args=[study.pk]))
    assert response.status_code == 302
    report = ClinicalReport.objects.get(study=study)
    assert report.version == 1

    response = doctor_client.get(reverse("reports:download", args=[study.pk, report.version]))
    assert response.status_code == 200
    assert "10000001.pdf" in response["Content-Disposition"]

    response = doctor_client.post(
        reverse("reports:email", args=[study.pk, report.version]),
        {"confirm": "on"},
    )
    assert response.status_code == 302
    assert len(mail.outbox) == 1
```

```python
def test_patient_cannot_view_own_draft(self, patient_client, study):
    response = patient_client.get(reverse("studies:detail", args=[study.pk]))
    assert response.status_code == 403


def test_access_denied_is_logged(self, patient_client, study):
    patient_client.get(reverse("studies:detail", args=[study.pk]))
    assert study.events.filter(kind=StudyEvent.Kind.ACCESS_DENIED).exists()
```

El primer ejemplo prepara un arreglo con NaN y comprueba el error de dominio antes de OpenCV. El
segundo recorre publicación, generación, descarga y correo con un cliente autenticado y verifica
códigos, versión, nombre de descarga y bandeja de salida. El tercero demuestra que un paciente no
ve un borrador ajeno o propio sin publicar y que el intento queda auditado.

## 8.5 Prácticas de calidad, TDD y CI

- Spec 001: ante un NaN, un infinito o un arreglo vacío, preprocess_image debe elevar
  PreprocessError; create_study debe dejar el estudio en draft con la nota y sin predicción; las
  imágenes válidas deben conservar el contrato (1, 512, 512, 1) float32 en [0, 1].
- TDD: la línea base era 289 pruebas. Se agregaron cuatro pruebas en test_ml.py y una de integración
  en test_studies.py. En rojo fallaron test_rejects_nan, test_rejects_infinite y
  test_rejects_empty_array con DID NOT RAISE o cv2.error; tras implementar _validate_array y
  capturar PreprocessError, la selección y la suite completa quedaron en verde.
- pre-commit ejecuta higiene de archivos, Ruff con --fix, ruff-format y uv-lock; check-added-large-files
  limita los archivos a 2048 KB, razón por la cual las figuras del informe se optimizaron.
- GitHub Actions ejecuta Calidad y pruebas con PostgreSQL 17, y Manual del equipo exige actualizar
  MANUAL_EQUIPO.md cuando un PR toca código o infraestructura. Las plantillas de issue y PR, labels y
  Dependabot completan el gobierno del repositorio.
- Hallazgo y corrección: el bump de Django a 6.1.4 (PR #7) introdujo el aviso
  RemovedInDjango2028Warning: The EMAIL_TIMEOUT setting is deprecated. Migrate to MAILERS before
  Django 2028. Como pytest tiene filterwarnings = error, el CI de main falló desde el 9 de diciembre.
  En este PR se añadió un filtro específico para los avisos EMAIL_* y get_connection() de esa clase,
  manteniendo error para cualquier otro warning; make check queda en verde y la migración a MAILERS
  se registra como trabajo futuro.

# 9. Despliegue, operación y rollback

## 9.1 Contenedor e imagen

El Dockerfile parte de python:3.13-slim, instala libgl1, libglib2.0-0 y curl, copia uv 0.13 desde
ghcr.io/astral-sh/uv y ejecuta uv sync --frozen --no-dev --extra ml con pyproject.toml, uv.lock,
.python-version y README.md. Después copia el proyecto, ejecuta collectstatic con DEBUG=False y
claves de build, expone el puerto 8000 y usa ./scripts/start.sh como comando. scripts/start.sh
aplica migraciones, recolecta estáticos y arranca Gunicorn con src.config.wsgi:application, bind
0.0.0.0:${PORT:-8000}, workers ${WEB_CONCURRENCY:-3}, timeout 120 y logs de acceso y error a la
salida estándar. docker-compose.yml reproduce el entorno con PostgreSQL 17 alpine, healthcheck
pg_isready, web en el puerto local 8765 y volúmenes postgres_data y media_data.

## 9.2 Railway y estado público

railway.json declara builder DOCKERFILE, dockerfilePath Dockerfile, healthcheckPath /salud/,
healthcheckTimeout 120, restartPolicyType ON_FAILURE y restartPolicyMaxRetries 5. README.md y
docs/publicacion.md indican que el servicio está conectado al repositorio javier-henao/UAO-Neumonia,
rama main, y que no se usa railway up para publicar: cada push a main dispara el build. El modelo
vive en el volumen /app/data/model/conv_MLP_84.h5 y las radiografías y PDF en /app/data/media; la
base de datos es el PostgreSQL administrado por Railway. La verificación externa del 16 de diciembre
de 2026 devolvió HTTP 200 en / y en /salud/ con el JSON de la Figura 14. Los costos y la
configuración exacta de variables en Railway no son verificables desde el repositorio: quedan como
pendientes.

## 9.3 Secretos y variables de entorno

**Tabla 17. Variables de entorno documentadas (sin valores reales).**

| Variable | Propósito | ¿Secreta? | Nota |
|---|---|---|---|
| DJANGO_SECRET_KEY | Firma de sesiones y tokens | Sí | Obligatoria en producción; settings falla con la clave de desarrollo |
| DJANGO_DEBUG | Activa o desactiva modo depuración | No | False en producción |
| DJANGO_ALLOWED_HOSTS | Hosts permitidos | No | Lista separada por comas; debe incluir el dominio de Railway |
| DJANGO_CSRF_TRUSTED_ORIGINS | Orígenes confiables para CSRF | No | https://dominio en producción |
| DATABASE_URL | Conexión a PostgreSQL | Sí | La inyecta Railway; no versionar credenciales |
| ML_DEMO_MODE | True usa heurística docente; False usa el modelo real | No | En producción verificado False |
| ML_MODEL_PATH | Ruta del artefacto .h5 | No | Por defecto artifacts/model/conv_MLP_84.h5; en Railway /app/data/model/conv_MLP_84.h5 |
| ML_MAX_UPLOAD_BYTES | Límite de subida | No | 15728640 bytes (15 MB) por defecto |
| DJANGO_EMAIL_BACKEND | Backend de correo | No | Consola por defecto; SMTP en producción cuando se configure |
| EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS | Servidor SMTP | Parcial | Valores de ejemplo en .env.example; destino real pendiente |
| EMAIL_HOST_USER, EMAIL_HOST_PASSWORD | Credenciales SMTP | Sí | Nunca versionar; usar variables de Railway |
| DEFAULT_FROM_EMAIL | Remitente | No | Dominio verificado pendiente |
| DJANGO_MEDIA_ROOT | Carpeta de medios privados | No | En Railway /app/data/media |
| DJANGO_SECURE_COOKIES, DJANGO_SECURE_SSL_REDIRECT, DJANGO_SECURE_HSTS_SECONDS | Endurecimiento HTTPS | No | Por defecto seguros cuando DEBUG=False |
| WEB_CONCURRENCY | Número de workers de Gunicorn | No | 3 por defecto |
| LOG_LEVEL | Nivel de logs | No | INFO por defecto |

## 9.4 Operación, logs y rollback

Los logs de la aplicación salen a stdout/stderr: Gunicorn registra acceso y errores, y
RequestAuditMiddleware registra método, ruta, estado y duración con el X-Request-ID de la petición.
El healthcheck de Railway consulta /salud/ y reinicia el contenedor si falla. No hay integración de
monitoreo, alertas ni presupuesto de costos en el repositorio; se declaran pendientes y se
medirían con los dashboards y la facturación de Railway más una sonda periódica a /salud/.

Rollback: no existe RUNBOOK.md ni una prueba de rollback documentada. El procedimiento propuesto,
no ensayado en producción, es: (1) revertir el commit problemático en main con git revert y hacer
push para que Railway reconstruya desde el código versionado; o (2) redeploy de un build anterior
sano desde Railway; luego verificar /salud/, revisar logs y confirmar que las migraciones aplicadas
sean compatibles hacia atrás. Las migraciones deben diseñarse expand-contract para no romper datos
durante un rollback. Esta ausencia se registra como riesgo y trabajo futuro.

# 10. Experimentos, MLflow, métricas y resultados

No se usó MLflow ni hay experimentos de entrenamiento registrados en el repositorio: el modelo
conv_MLP_84.h5 es un artefacto del curso que el proyecto carga, no entrena ni ajusta. Tampoco hay
matriz de confusión, exactitud, sensibilidad, especificidad ni curvas ROC en el repositorio. La
Model Card de docs/modelo.md está marcada como pendiente en fuente de datos, métricas globales,
métricas por subgrupo, sesgos y fecha/hash de validación. Inventar esas cifras violaría el principio
de honestidad académica del proyecto.

**Tabla 18. Pruebas de humo del modelo documentadas en docs/modelo.md.**

| Prueba | Resultado documentado | Alcance |
|---|---|---|
| Carga del .h5 | Correcta con TensorFlow 2.22 y Keras 3.16 | Verificación técnica local documentada |
| Entrada y salida | (None, 512, 512, 1) / (None, 3) | Contrato de forma |
| Capas | 57 capas; conv10_thisone presente | Requisito para Grad-CAM |
| Predicción DICOM | Clase viral, probabilidad > 95 % | Prueba de humo, no validación clínica |
| Predicción JPEG | Clase bacteriana, probabilidad > 88 % | Prueba de humo, no validación clínica |
| Grad-CAM | Generado y superpuesto correctamente | Prueba de humo; en un caso se concentró en bordes y electrodos |
| Tiempo de inferencia | Menos de 1 s tras cargar el modelo en CPU | Medición local documentada |

Cómo se mediría el desempeño real: con un conjunto etiquetado y autorizado, separación estratificada
de entrenamiento, validación y prueba, métricas por clase (sensibilidad, especificidad, VPP, VPN, F1
y AUC), matriz de confusión, calibraración de probabilidades y análisis por subgrupos (sexo, edad,
equipo, proyección). Para Grad-CAM se podría medir localización con pointing game o IoU sobre
anotaciones radiólogas. Todo lo anterior exige aprobación de comité de ética y no se presenta como
hecho. El proyecto se apoya en CRISP-DM para ordenar el ciclo y en ASUM-DM para auditar artefactos,
datos, modelo y decisiones.

# 11. Modelo, ética, licencia, sesgos y limitaciones

## 11.1 Modelo y Model Card mínima

**Tabla 19. Estado de la Model Card mínima (docs/modelo.md).**

| Campo | Valor o estado |
|---|---|
| Nombre y versión | conv_MLP_84 · h5-d9548ff6fd2c |
| Arquitectura descrita por el proyecto original | 5 bloques convolucionales con skip, 16/32/48/64/80 filtros 3 × 3, pooling, densas 1024/1024/3, dropout 20 % en bloques 4, 5 y tras primera densa |
| Entrada y salida | 512 × 512 gris; 3 clases en orden 0 bacteriana, 1 normal, 2 viral |
| Capa Grad-CAM | conv10_thisone |
| Fuente de datos | Pendiente |
| Tamaño y composición | Pendiente |
| Métricas globales | Pendiente |
| Métricas por subgrupo | Pendiente |
| Sesgos conocidos | Pendiente; evidencia anecdótica de activación en bordes y material externo |
| Uso previsto | Apoyo educativo, no diagnóstico |
| Fuera de uso | Decisiones clínicas autónomas |
| Responsable | Docente y equipo del curso |
| Fecha y hash de validación | Pendiente |

## 11.2 Ética, privacidad y marco legal

El proyecto declara de forma permanente que no es un dispositivo médico, no emite diagnósticos y no
reemplaza la lectura de un profesional. No se usan datos de pacientes reales en el repositorio, en
las pruebas ni en las capturas: los datos de demostración son sintéticos y el estudio se genera con
una imagen de tórax simulada. Los pesos y datos crudos están fuera de Git; el acceso del paciente
exige consentimiento de datos y el correo exige autorización expresa. El README cita los principios
de la Ley 1581 de 2012 (Colombia) y las políticas de la Universidad Autónoma de Occidente. Antes de
usar datos reales se requiere validación clínica, comité de ética y certificaciones sanitarias. El
informe no reproduce correos reales, tokens, contraseñas ni contenidos de .env.

## 11.3 Sesgos y limitaciones conocidas

- El modelo proviene de un entrenamiento anterior; se desconoce la composición de datos, el país o
  la población de origen y su licencia específica. El orden de clases es una convención verificada
  en el artefacto del curso y debe comprobarse siempre antes de usar otro .h5.
- La explicabilidad Grad-CAM puede resaltar bordes, electrodos o artefactos; no prueba causalidad
  clínica. En modo demostración el mapa es de referencia y así se etiqueta.
- La confianza calibrada del modelo no está medida; una probabilidad alta no es un diagnóstico.
- El sistema no sustituye la revisión profesional y no debe usarse con pacientes reales sin
  aprobación ética y regulatoria.
- Deuda técnica: migrar EMAIL_* a MAILERS antes de Django 2028; configurar SMTP real y dominio;
  proteger main con revisión obligatoria; añadir pruebas de accesibilidad con usuarios y lectores
  de pantalla; documentar rollback y costos; actualizar README y CONSTITUTION a la versión real de
  Django; ampliar cobertura de comandos de gestión y ramas TensorFlow.
- Fuera de alcance: historia clínica institucional, HL7/FHIR, PACS, firma electrónica, 2FA,
  aplicación móvil nativa, monitoreo de deriva y reentrenamiento.

## 11.4 Licencias y créditos

El código de esta adaptación se distribuye bajo licencia MIT (LICENSE, Copyright 2026 Javier
Henao). El proyecto original dalquinones/UAO-Neumonia se acredita en README.md a Isabella Torres
Revelo y Nicolás Díaz Salazar; el repositorio local conserva su detector_neumonia.py en docs/legacy
solo como referencia histórica. Los pesos conv_MLP_84.h5 no se versionan y su uso autorizado
proviene del canal del curso; su licencia debe documentarse antes de cualquier uso distinto al
académico. La tipografía Atkinson Hyperlegible se incluye en static/fonts como recurso de interfaz.

# 12. Conclusiones, trabajo futuro y lecciones aprendidas

Conclusiones:

1. El proyecto demuestra el ciclo completo de IA aplicada: problema, datos e imágenes, inferencia,
   explicabilidad, revisión humana, entrega, auditoría y operación en la nube.
2. La separación entre Django, servicios de dominio y pipeline de imágenes permitió pasar de un
   prototipo de escritorio con fallos a una aplicación multiusuario con 294 casos de prueba, 89 %
   de cobertura, PDF versionado y trazabilidad por estudio.
3. El despliegue público está operativo y verificado: /salud/ responde HTTP 200 con base de datos
   disponible y modelo real montado (demo_mode false, model_available true).
4. El modo demostración etiquetado, la privacidad de medios y la revisión profesional obligatoria
   son decisiones que reducen el riesgo de presentar resultados no validados como diagnósticos.
5. La honestidad sobre los límites (sin métricas clínicas, sin SMTP real, sin comité de ética,
   CI de main afectado por una deprecación) es parte del entregable y muestra madurez de ingeniería.

**Tabla 20. Trabajo futuro priorizado.**

| Prioridad | Acción | Motivación y punto de partida |
|---|---|---|
| Alta | Migrar la configuración de correo a MAILERS | Django 6.1.4 deprecó EMAIL_*; hacerlo antes de Django 2028 y retirar el filtro de pytest |
| Alta | Configurar SMTP real y dominio verificado | Envío real pendiente; hoy el backend de consola se marca simulado |
| Alta | Proteger main y exigir revisión en PRs | CONSTITUTION.md lo deja pendiente; los PR #4 a #7 entraron sin revisión humana visible |
| Alta | Completar Model Card y validación clínica con comité de ética | Métricas, sesgos y fuente de datos están pendientes; no usar pacientes reales antes |
| Media | Añadir RUNBOOK y ensayar rollback | No hay procedimiento probado ni documentado de recuperación |
| Media | Probar accesibilidad con personas y lectores de pantalla | Hay base técnica; falta evidencia de usuario |
| Media | Monitoreo de deriva, métricas por subgrupo y costos | Roadmap de CONSTITUTION; medir con /salud/, logs de Railway y facturación |
| Media | Actualizar README y CONSTITUTION a Django 6.1.4 y al estado de CI | Evitar desactualización documental |
| Baja | Ampliar cobertura de email_test, model_status y ramas TensorFlow | Subir la cobertura de core y ml por encima del 89 % actual |

Lecciones aprendidas: escribir la spec y las pruebas antes de tocar el pipeline evitó errores
silenciosos con NaN e infinitos; etiquetar el modo demostración preserva la honestidad académica;
servir medios por vistas autenticadas y separar los servicios de dominio simplifica la auditoría;
las actualizaciones automáticas de dependencias requieren leer los avisos de deprecación y ejecutar
la suite; y documentar el estado real (incluidos los pendientes) hace que el informe sea útil para
el docente, el equipo y cualquier persona que retome el proyecto.

# 13. Anexos

## Anexo A. Comandos de reproducción

```bash
# Clonar e instalar
git clone https://github.com/javier-henao/UAO-Neumonia.git
cd UAO-Neumonia
uv sync --frozen
cp .env.example .env

# Base de datos local y datos sintéticos
createdb uao_neumonia
uv run python manage.py migrate
uv run python manage.py seed_demo

# Ejecutar en desarrollo
uv run python manage.py runserver 127.0.0.1:8765

# Calidad
make check
make test-cov
make deploy-check
uv run pre-commit run --all-files

# Modelo real (opcional, requiere el .h5 autorizado)
uv sync --extra ml
make model-status

# Informe final
make informe
make commands
make audit

# Docker
make docker-build
make docker-up
```

La referencia completa de targets, scripts, extras y variables está en docs/COMANDOS.md.

## Anexo B. Variables de entorno

Ver la Tabla 17 de la sección 9.3. El archivo .env.example documenta las variables mínimas:
DJANGO_SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS,
DATABASE_URL, ML_DEMO_MODE, ML_MODEL_PATH, ML_MAX_UPLOAD_BYTES, DJANGO_EMAIL_BACKEND, EMAIL_HOST,
EMAIL_PORT, EMAIL_USE_TLS, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, DEFAULT_FROM_EMAIL y LOG_LEVEL.
Ningún valor real de producción se incluye en este informe.

## Anexo C. Endpoints principales

**Tabla 21. Rutas publicadas por la aplicación.**

| Método | Ruta | Propósito | Acceso |
|---|---|---|---|
| GET | / | Portada pública | Público |
| GET | /como-funciona/ | Explicación del flujo y los módulos | Público |
| GET | /para-pacientes/ | Información para pacientes | Público |
| GET | /privacidad/ | Política de privacidad y datos | Público |
| GET | /salud/ | Health check JSON | Público |
| GET, POST | /cuenta/entrar/ | Inicio de sesión por usuario o correo | Público |
| POST | /cuenta/salir/ | Cierre de sesión | Autenticado |
| GET, POST | /cuenta/perfil/ | Datos de la cuenta | Autenticado |
| GET, POST | /cuenta/clave/ | Cambio de contraseña | Autenticado |
| GET | /panel/ | Panel del profesional | Doctor o admin |
| GET | /pacientes/ | Listado y búsqueda de pacientes | Doctor o admin |
| GET, POST | /pacientes/nuevo/ | Registro de paciente | Doctor o admin |
| GET | /pacientes/<cedula>/ | Expediente | Doctor o admin |
| GET, POST | /pacientes/<cedula>/editar/ | Edición de paciente | Doctor o admin |
| POST | /pacientes/<cedula>/acceso/ | Crear cuenta del portal | Doctor o admin |
| GET | /pacientes/mi-historial/ | Historial de estudios publicados | Paciente |
| GET | /pacientes/mis-datos/ | Datos personales y consentimientos | Paciente |
| GET, POST | /estudios/nuevo/ | Carga de radiografía | Doctor o admin |
| GET | /estudios/<uuid>/ | Detalle del estudio | Doctor o paciente propietario publicado |
| POST | /estudios/<uuid>/publicar/ | Publicar con impresión y recomendaciones | Doctor o admin |
| GET | /estudios/<uuid>/imagen/ | Radiografía original | Doctor o paciente autorizado |
| GET | /estudios/<uuid>/mapa/ | Mapa de calor | Doctor o paciente autorizado |
| GET | /informes/ | Listado de informes | Doctor o admin |
| POST | /informes/<uuid>/generar/ | Generar nueva versión PDF | Doctor o admin |
| GET | /informes/<uuid>/<version>/ | Descargar PDF como cedula.pdf | Doctor o paciente autorizado |
| GET, POST | /informes/<uuid>/<version>/correo/ | Enviar informe con confirmación | Doctor o admin |
| GET, POST | /admin/ | Django Admin | Staff o superusuario |

## Anexo D. Preguntas frecuentes de sustentación

**¿Por qué Django y no una SPA con API?** El equipo priorizó menor superficie de ataque, plantillas
server-side accesibles y velocidad de entrega; el dominio se separa en servicios y el pipeline de
imágenes no depende del framework.

**¿Qué pasa si no están los pesos del modelo?** La aplicación funciona con ML_DEMO_MODE=True y
DemoPredictor; la interfaz, el PDF y la bitácora lo etiquetan como demostración. Si ML_DEMO_MODE es
False y faltan pesos, get_predictor lanza ModelUnavailable y create_study deja el estudio en
borrador con la nota.

**¿Cómo se calcula Grad-CAM?** Se construye un modelo auxiliar con la salida de conv10_thisone y la
predicción, se calcula el gradiente de la clase ganadora respecto a los mapas de activación, se
promedian los gradientes, se ponderan los canales, se aplica ReLU y se normaliza el mapa. Si falla,
se devuelve un mapa de referencia con warning.

**¿Cómo garantizan que un paciente no vea estudios ajenos?** Study.can_be_viewed_by exige que el
usuario sea paciente, tenga patient_profile del mismo paciente y que el estudio esté publicado. Las
vistas de archivos y PDF usan la misma regla y registran access_denied cuando se intenta vulnerar.

**¿Cómo se versiona el PDF?** generate_report calcula la siguiente versión a partir de la última,
guarda informe-vN.pdf con SHA-256 propio y la restricción única por estudio y versión impide
duplicados. La descarga conserva el nombre cedula.pdf y nunca sobrescribe versiones anteriores.

**¿El correo se envía de verdad?** En desarrollo y pruebas usa backend de consola o en memoria y se
marca como simulado. El envío SMTP real está implementado y probado con backend locmem, pero la
configuración SMTP y el dominio verificado en Railway están pendientes.

**¿El modelo está validado clínicamente?** No. Las pruebas de humo de docs/modelo.md verifican carga,
predicción y Grad-CAM, pero no sensibilidad, especificidad ni seguridad. La Model Card está pendiente
y se requiere comité de ética antes de usar datos reales.

**¿Por qué el CI de main estaba en rojo?** El PR #7 de Dependabot subió Django a 6.1.4 y ese
cambio marcó EMAIL_TIMEOUT y otros ajustes EMAIL_* como deprecados. pytest usa
filterwarnings=error y la suite falló. Este PR agrega un filtro específico para esos avisos,
mantiene error para lo demás y deja make check en verde; la migración a MAILERS queda como deuda.

**¿Cómo se reproduce el informe?** Con make informe se regeneran portada, diagramas y DOCX a partir
de docs/INFORME_FINAL_UAO_NEUMONIA.md. make commands verifica que docs/COMANDOS.md cubra targets,
scripts, extras y variables; make audit revisa estructura, pruebas mínimas y comandos.

**¿Qué no hace el proyecto?** No entrena modelos, no es un dispositivo médico, no integra HL7/FHIR
ni PACS, no ofrece app móvil nativa ni API REST pública, no tiene firma electrónica ni 2FA y no usa
MLflow ni LLM generativo.

## Anexo E. Índice de figuras y capturas

**Tabla 22. Figuras incluidas en el informe.**

| Figura | Archivo | Origen y fecha | Sección |
|---|---|---|---|
| Portada | docs/figures/informe/cover_informe.jpg | Generada con scripts/build_informe_cover.py a partir del banner UAO | Portada |
| 1 | docs/figures/informe/diagrama_modelo_datos.jpg | Generada con scripts/build_informe_figures.py | 3.3 |
| 2 | docs/figures/informe/diagrama_arquitectura.jpg | Generada con scripts/build_informe_figures.py | 4.1 |
| 3 | docs/figures/informe/diagrama_flujo_inferencia.jpg | Generada con scripts/build_informe_figures.py | 4.2 |
| 4 | docs/figures/informe/diagrama_cicd.jpg | Generada con scripts/build_informe_figures.py | 4.4 |
| 5 | docs/figures/informe/produccion_inicio.jpg | Captura real de producción, 16 dic 2026 | 6.1 |
| 6 | docs/figures/informe/produccion_responsive.jpg | Capturas reales de producción en escritorio y móvil, 16 dic 2026 | 6.1 |
| 7 | docs/figures/informe/produccion_como_funciona.jpg | Captura real de producción, 16 dic 2026 | 6.1 |
| 8 | docs/figures/informe/panel_profesional.jpg | Captura local con datos sintéticos seed_demo, 16 dic 2026 | 6.2 |
| 9 | docs/figures/informe/expediente.jpg | Captura local con datos sintéticos seed_demo, 16 dic 2026 | 6.2 |
| 10 | docs/figures/informe/nuevo_estudio.jpg | Captura local con datos sintéticos seed_demo, 16 dic 2026 | 6.3 |
| 11 | docs/figures/informe/estudio_detalle.jpg | Captura local con datos sintéticos seed_demo, 16 dic 2026 | 6.3 |
| 12 | docs/figures/informe/informe_correo.jpg | Captura local con datos sintéticos seed_demo, 16 dic 2026 | 6.4 |
| 13 | docs/figures/informe/portal_paciente.jpg | Captura local con datos sintéticos seed_demo, 16 dic 2026 | 6.5 |
| 14 | docs/figures/informe/salud.jpg | Respuesta real de /salud/, 16 dic 2026 | 6.7 |

## Anexo F. Referencias internas

- README.md: descripción, stack, inicio rápido, credenciales de demostración, pipeline, correo,
  pruebas, modelo real, despliegue y licencia.
- CONSTITUTION.md: propósito, alcance, stack, convenciones, calidad, decisiones y roadmap.
- MANUAL_EQUIPO.md: manual vivo para Daniela, Jorge y Javier; puesta en marcha, comandos,
  arquitectura, modelo, PRs, Railway, problemas frecuentes y sección 18 de OpenCode, MCP y skills.
- CONTRIBUTING.md y CODE_OF_CONDUCT.md: reglas de contribución y convivencia.
- docs/arquitectura.md: contexto, componentes, flujos, seguridad y decisiones.
- docs/modelo.md: artefacto, arquitectura heredada, activación, pruebas de humo, Grad-CAM, Model Card
  mínima y ética.
- docs/publicacion.md: creación del repositorio, colaboradores, protección de main, política de PRs y
  conexión con Railway.
- specs/001-validacion-preprocesamiento/spec.md, plan.md y tasks.md: especificación y criterios de
  aceptación.
- docs/tdd/2026-12-07-validacion-preprocesamiento.md: evidencia rojo, verde y refactor.
- docs/auditorias/skillspector-radiografia-segura.md y .json: auditoría de la skill.
- docs/engram/2026-12-07-validacion-preprocesamiento.md: memoria de Engram y configuración MCP.
- docs/legacy/README.md y detector_neumonia.py: código original y fallos conocidos.
- docs/COMANDOS.md: referencia de comandos, scripts, extras y variables.
- .env.example, pyproject.toml, uv.lock, Makefile, Dockerfile, docker-compose.yml, railway.json,
  scripts/start.sh y .github/workflows/: configuración reproducible, calidad, contenedor y CI/CD.
