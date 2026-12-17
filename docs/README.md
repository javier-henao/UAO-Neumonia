# Documentación

| Documento | Contenido |
|---|---|
| [`arquitectura.md`](arquitectura.md) | Componentes, flujos, límites de seguridad y decisiones. |
| [`modelo.md`](modelo.md) | Modelo, Grad-CAM, activación de pesos y Model Card. |
| [`legacy/`](legacy/) | Código original conservado como referencia y sus fallos conocidos. |
| [`publicacion.md`](publicacion.md) | Pasos para publicar en GitHub, colaboradores y política de PRs. |
| [`../MANUAL_EQUIPO.md`](../MANUAL_EQUIPO.md) | Manual vivo del equipo: setup, comandos, modelo, PRs y Railway. |
| [`../specs/001-validacion-preprocesamiento/spec.md`](../specs/001-validacion-preprocesamiento/spec.md) | Spec de validación con criterios de aceptación. |
| [`tdd/2026-12-07-validacion-preprocesamiento.md`](tdd/2026-12-07-validacion-preprocesamiento.md) | Evidencia TDD rojo → verde → refactor. |
| [`auditorias/skillspector-radiografia-segura.md`](auditorias/skillspector-radiografia-segura.md) | Auditoría SkillSpector de la skill del proyecto. |
| [`engram/2026-12-07-validacion-preprocesamiento.md`](engram/2026-12-07-validacion-preprocesamiento.md) | Decisión guardada en Engram y configuración MCP. |
| [`capturas/`](capturas/) | Capturas reales de la interfaz en claro, oscuro y móvil. |
| [`COMANDOS.md`](COMANDOS.md) | Referencia de targets, scripts, extras, variables de entorno y endpoints. |
| [`INFORME_FINAL_UAO_NEUMONIA.md`](INFORME_FINAL_UAO_NEUMONIA.md) | Fuente Markdown del informe final para el docente. |
| [`INFORME_FINAL_UAO_NEUMONIA.docx`](INFORME_FINAL_UAO_NEUMONIA.docx) | Informe final Word con branding UAO generado con `make informe`. |
| [`figuras/informe/`](figures/informe/) | Portada institucional, diagramas propios y capturas del informe final. |

Reglas:

- Un documento, un tema.
- Fechas en ISO (`AAAA-MM-DD`).
- Enlaza cada documento desde la constitución o el README.
- No subas datos sensibles, radiografías reales ni pesos del modelo.
