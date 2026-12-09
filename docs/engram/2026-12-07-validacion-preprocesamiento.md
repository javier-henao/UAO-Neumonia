# Memoria del proyecto en Engram

| Campo | Valor |
|---|---|
| Proyecto | `uao-neumonia` |
| Memoria | `#1` |
| Tipo | `decision` |
| Título | Validar NaN e infinitos en el preprocesamiento |
| Fecha | 2026-12-07 |
| Scope | project |

## Decisión guardada

> `preprocess_image` rechaza arreglos vacíos, no numéricos, `NaN` e infinitos con
> `PreprocessError`; `create_study` deja el estudio en `draft` y registra la nota.
> Evidencia: 294 pruebas y `make check` en verde.

## Cómo se guardó

```bash
engram save \
  "Validar NaN e infinitos en el preprocesamiento" \
  "Decisión: preprocess_image rechaza arreglos vacíos, no numéricos, NaN e infinitos con PreprocessError; create_study deja el estudio en draft y registra la nota. Evidencia: 294 pruebas y make check en verde." \
  --type decision --project uao-neumonia
```

## Cómo se recupera

```bash
engram search "preprocesamiento" --project uao-neumonia
```

## MCP en OpenCode

El servidor está declarado en [`.opencode/opencode.json`](../../.opencode/opencode.json):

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

Al abrir OpenCode dentro de `UAO-Neumonia`, Engram se carga como MCP y expone las herramientas
`mem_save`, `mem_search` y `mem_context`. La sesión actual se movió a la carpeta del proyecto y
el servidor quedó conectado.

> La memoria es local. No contiene datos de pacientes ni secretos.
