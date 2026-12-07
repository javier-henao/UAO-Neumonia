# 🤝 Guía de contribución

¡Gracias por tu interés en contribuir a **UAO Neumonía**!

La documentación central del proyecto vive en [`CONSTITUTION.md`](./CONSTITUTION.md).

> 📘 **Antes de tu primera contribución**, lee [`CONSTITUTION.md`](./CONSTITUTION.md)
> (stack, decisiones y convenciones) y el [Código de conducta](./CODE_OF_CONDUCT.md).

---

## 📑 Tabla de contenidos

- [Requisitos previos](#-requisitos-previos)
- [Configuración del entorno](#-configuración-del-entorno)
- [Flujo de trabajo con Git](#-flujo-de-trabajo-con-git)
- [Estándares de código](#-estándares-de-código)
- [Mensajes de commit](#-mensajes-de-commit)
- [Pull Requests](#-pull-requests)
- [Reportar issues](#-reportar-issues)
- [Regla de oro: mantener la constitución](#-regla-de-oro-mantener-la-constitución)

---

## ✅ Requisitos previos

| Herramienta | Versión | Notas |
|-------------|---------|-------|
| [Python](https://www.python.org/downloads/) | 3.13+ | Fijada en `.python-version` |
| [`uv`](https://docs.astral.sh/uv/getting-started/installation/) | Última estable | Gestor de paquetes y entornos |
| [Git](https://git-scm.com/) | Última estable | Control de versiones |
| [GitHub CLI](https://cli.github.com/) | Opcional | Facilita issues y PRs |

> ⚠️ **Regla del proyecto:** está **prohibido** usar `pip` o `requirements.txt`.
> Toda gestión de dependencias pasa por `uv`.

## ⚙️ Configuración del entorno

```bash
git clone git@github.com:<usuario>/uao-neumonia.git
cd uao-neumonia

createdb uao_neumonia
cp .env.example .env

make install                 # uv sync
make migrate                 # PostgreSQL
uv run pre-commit install    # hooks
make check                   # lint + formato + tipos + pruebas
```

> El proyecto requiere PostgreSQL. Sin `DATABASE_URL` válida, `make migrate` falla.
> Para cargar datos sintéticos de demostración: `make seed`.

## 🌿 Flujo de trabajo con Git

La rama **`main`** es la rama estable: **no se trabaja directamente sobre ella**.

1. Actualiza `main`:
   ```bash
   git checkout main && git pull
   ```
2. Crea una rama descriptiva:
   ```bash
   git checkout -b feat/nombre-corto
   ```
   | Prefijo | Uso |
   |---------|-----|
   | `feat/` | Nueva funcionalidad |
   | `fix/` | Corrección de bug |
   | `docs/` | Documentación |
   | `refactor/` | Refactorización |
   | `test/` | Pruebas |
   | `chore/` | Mantenimiento o configuración |
3. Desarrolla en commits pequeños y atómicos.
4. Abre un Pull Request hacia `main`.

### Fusión y limpieza de ramas

La regla del repositorio es **squash and merge + eliminar la rama del PR**:

- GitHub tiene activado `delete_branch_on_merge`, así que borra la rama automáticamente.
- El workflow `Eliminar rama fusionada` actúa como respaldo si la fusión se hizo desde la
  interfaz o si la rama no se borró.
- Para fusionar desde la terminal usa el target del Makefile:

  ```bash
  make pr-merge PR=123
  ```

  Equivale a `gh pr merge 123 --squash --delete-branch`.

No reutilices ramas ya fusionadas. Si necesitas volver a trabajar, crea una rama nueva desde
`main`.

### Manual del equipo

[`MANUAL_EQUIPO.md`](MANUAL_EQUIPO.md) es el documento vivo para Daniela, Jorge y Javier.
Cualquier PR que cambie `src/`, `templates/`, `static/`, `Dockerfile`, `railway.json`,
`Makefile`, `pyproject.toml` o `.github/workflows/` debe actualizarlo y agregar una fila en su
registro de cambios. El workflow `Manual del equipo` lo verifica y bloquea el PR si falta.

### TDD, spec y herramientas agénticas

- Toda mejora relevante empieza por una spec en `specs/` con criterios de aceptación.
- Se aplica TDD: prueba que falla → código mínimo → refactor → `make check`.
- La decisión técnica se guarda en Engram (MCP configurado en `.opencode/opencode.json`).
- Las skills del proyecto se auditan con SkillSpector antes de usarlas.
- No se eliminan pruebas existentes para “hacer pasar” un cambio.

> 💡 **Regla de oro:** nunca hagas `push` a `main` "para ver si funciona". Verifica
> localmente con `make check` antes de integrar.

## 🧹 Estándares de código

- **Estilo:** [PEP 8](https://peps.python.org/pep-0008/) y [PEP 257](https://peps.python.org/pep-0257/).
- **Tipado:** anotaciones en funciones y firmas públicas.
- **Nomenclatura:** `snake_case`, `PascalCase` (clases), `UPPER_CASE` (constantes).
- **Pruebas:** `pytest` con patrón **AAA** (*Arrange · Act · Assert*).
- **Lint y formato:** Ruff.

```bash
make lint     # uv run ruff check .
make format   # uv run ruff format .
make test     # uv run pytest
```

> ❌ **Nunca** subas secretos (`.env`, tokens, llaves), datos pesados ni entornos
> virtuales. Respeta el [`.gitignore`](./.gitignore).

## 📝 Mensajes de commit

Se usa la especificación de [Conventional Commits](https://www.conventionalcommits.org/):

```text
<tipo>(<ámbito opcional>): <descripción breve en imperativo>
```

| Tipo | Uso |
|------|-----|
| `feat` | Nueva funcionalidad |
| `fix` | Corrección de bug |
| `docs` | Documentación |
| `refactor` | Refactorización sin cambio de comportamiento |
| `style` | Formato, linting (sin cambio de lógica) |
| `test` | Pruebas |
| `chore` | Mantenimiento o configuración |

## 🔀 Pull Requests

1. Verifica que tu rama esté actualizada respecto a `main`.
2. Abre el PR y completa la plantilla oficial.
3. Usa un título con prefijo convencional y mantén el PR **acotado a un solo propósito**.
4. Marca los checklist aplicables (pruebas, lint, `uv.lock`, `CONSTITUTION.md`, etc.).
5. La integración se realiza por **Squash & Merge** (salvo indicación contraria).

## 🐞 Reportar issues

Usa las plantillas disponibles en `.github/ISSUE_TEMPLATE/` (bug, funcionalidad, spike)
e incluye contexto, pasos para reproducir y evidencia cuando aplique.

## 🏛️ Regla de oro: mantener la constitución

> Cualquier cambio **arquitectónico, tecnológico o de proceso** debe reflejarse en
> [`CONSTITUTION.md`](./CONSTITUTION.md). El checklist del PR lo verifica de forma explícita.

---

## 📄 Licencia

Al contribuir, aceptas que tus aportes se distribuyan bajo la [Licencia MIT](./LICENSE).
