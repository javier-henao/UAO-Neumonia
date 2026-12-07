# Arquitectura

## Contexto

```mermaid
flowchart LR
    P[Profesional] --> W[Web Django]
    A[Paciente] --> W
    W --> DB[(PostgreSQL)]
    W --> FS[(Almacenamiento privado)]
    W --> ML[Pipeline de imágenes]
    ML --> TF[TensorFlow opcional]
    W --> SMTP[Servidor SMTP]
    W --> PDF[ReportLab]
```

## Componentes

| Componente | Responsabilidad | No hace |
|---|---|---|
| `src/core` | Portada, panel, salud, middleware, comandos | Inferencia |
| `src/accounts` | Usuario, rol, autenticación por correo | Datos clínicos |
| `src/patients` | Paciente, consentimientos, portal | Inferencia |
| `src/studies` | Estudio, carga, orquestación, eventos | Generar PDF |
| `src/reports` | PDF versionado, correo, entregas | Leer imágenes crudas |
| `src/ml` | Pipeline de imágenes y explicabilidad | Acceso a base de datos |
| `src/config` | Settings, URLs, WSGI/ASGI | Lógica de negocio |

## Flujo de carga

```mermaid
sequenceDiagram
    actor D as Profesional
    participant V as Vista de estudio
    participant S as Servicio
    participant ML as Pipeline
    participant DB as PostgreSQL
    participant FS as Almacenamiento

    D->>V: POST cédula + archivo
    V->>S: create_study()
    S->>DB: Study(draft)
    S->>FS: guardar original
    S->>ML: read → preprocess → predict → explain
    ML-->>S: Prediction
    S->>FS: guardar mapa de calor
    S->>DB: Study(processed) + eventos
    S-->>V: estudio
    V-->>D: redirección al detalle
```

## Flujo de publicación y entrega

```mermaid
sequenceDiagram
    actor D as Profesional
    participant V as Vista
    participant RS as Report service
    participant DB as PostgreSQL
    participant FS as Almacenamiento
    participant M as SMTP

    D->>V: impresión + recomendaciones
    V->>DB: Study(published) + evento
    D->>V: generar PDF
    V->>RS: generate_report()
    RS->>FS: informe-vN.pdf
    RS->>DB: ClinicalReport(vN) + evento
    D->>V: descargar o enviar
    V->>RS: send_report_email()
    RS->>M: adjunto <cedula>.pdf
    RS->>DB: EmailDelivery + evento
```

## Límites de seguridad

- `MEDIA_URL` no se publica en `urls.py`.
- Cada archivo se sirve por una vista que verifica sesión, rol y propiedad.
- Los nombres internos usan UUID y versión; el nombre de descarga usa la cédula.
- El paciente solo accede a estudios publicados propios.
- Los intentos de acceso denegado se registran.
- El correo exige consentimiento y deja rastro del intento.
- En producción: `DEBUG=False`, `SECRET_KEY` obligatoria, `ALLOWED_HOSTS`, cookies seguras,
  HSTS configurable y proxy SSL.

## Decisiones

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| Django server-side | SPA + API | Menos superficie, plantillas accesibles y entrega más rápida |
| PostgreSQL | SQLite | Requisito del curso y despliegue en Railway |
| PDF en servidor | Captura de pantalla | Documento real, titulado y versionado |
| Medios privados | `MEDIA_URL` público | Privacidad de radiografías |
| Predictor demo etiquetado | Resultados aleatorios sin aviso | Honestidad académica |
| TensorFlow opcional | Dependencia obligatoria | Instalación liviana y CI estable |
| Versionado de informes | Sobrescribir PDF | Reimpresión y auditoría |

## Despliegue

```text
Railway
├── Web (Dockerfile, Gunicorn)
├── PostgreSQL administrado
└── Volumen /app/media
```

`scripts/start.sh` aplica migraciones, recolecta estáticos y arranca Gunicorn. El healthcheck
es `/salud/`.
