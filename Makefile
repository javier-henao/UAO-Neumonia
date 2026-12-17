# =============================================================================
# UAO Neumonía — automatización de tareas
# =============================================================================

SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help install install-ml dev pre-commit-install pre-commit lint format format-check \
        typecheck test test-cov check db-create migrate makemigrations seed run model-status \
        email-test scan-skill superuser deploy-check docker-build docker-up docker-down pr-merge \
        informe-figures informe-cover informe commands audit clean

help: ## Muestra esta ayuda
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Sincroniza el entorno virtual e instala dependencias
	uv sync

install-ml: ## Instala TensorFlow para usar el modelo real
	uv sync --extra ml

dev: install pre-commit-install ## Prepara el entorno de desarrollo (sync + hooks)

pre-commit-install: ## Instala los hooks de pre-commit
	uv run pre-commit install

pre-commit: ## Ejecuta todos los hooks sobre el repositorio
	uv run pre-commit run --all-files

lint: ## Ejecuta Ruff (lint)
	uv run ruff check .

format: ## Formatea el código con Ruff
	uv run ruff format .

format-check: ## Verifica el formato sin modificarlo
	uv run ruff format --check .

typecheck: ## Verifica los tipos con ty
	uv run ty check src

test: ## Ejecuta las pruebas
	uv run pytest

test-cov: ## Ejecuta las pruebas con cobertura
	uv run pytest --cov=src --cov-report=term-missing

check: lint format-check typecheck test ## Verificación completa (lint + formato + tipos + pruebas)

db-create: ## Crea la base PostgreSQL local si no existe
	createdb uao_neumonia || true

migrate: ## Aplica migraciones
	uv run python manage.py migrate

makemigrations: ## Genera migraciones
	uv run python manage.py makemigrations

seed: ## Carga datos de demostración (idempotente)
	uv run python manage.py seed_demo

run: ## Levanta el servidor de desarrollo en 127.0.0.1:8765
	uv run python manage.py runserver 127.0.0.1:8765

email-test: ## Envía un correo de prueba: make email-test TO=correo
	uv run python manage.py email_test --to "$(TO)"

model-status: ## Verifica el modelo real y opcionalmente predice una imagen
	uv run python manage.py model_status

scan-skill: ## Audita la skill del proyecto con SkillSpector
	skillspector scan .opencode/skills/radiografia-segura/ --no-llm

superuser: ## Crea un superusuario
	uv run python manage.py createsuperuser

deploy-check: ## Verifica configuración de producción
	DJANGO_DEBUG=False \
	DJANGO_SECRET_KEY=deploy-check-only-key-with-more-than-fifty-characters-1234567890 \
	DJANGO_ALLOWED_HOSTS=example.com \
	uv run python manage.py check --deploy

docker-build: ## Construye la imagen Docker
	docker build -t uao-neumonia .

docker-up: ## Levanta app y PostgreSQL con Docker Compose
	docker compose up --build

docker-down: ## Detiene los contenedores
	docker compose down

pr-merge: ## Squash + merge + borra rama: make pr-merge PR=123
	@test -n "$(PR)" || (echo "Uso: make pr-merge PR=123" && exit 1)
	gh pr merge "$(PR)" --squash --delete-branch

informe-figures: ## Genera los diagramas propios del informe final
	uv run python scripts/build_informe_figures.py

informe-cover: ## Genera la portada institucional UAO del informe final
	uv run python scripts/build_informe_cover.py

informe: informe-cover informe-figures ## Genera el informe final Word con branding UAO
	uv run python scripts/build_informe_docx.py

commands: ## Verifica que docs/COMANDOS.md esté sincronizado con targets, scripts y endpoints
	uv run python scripts/check_commands_doc.py

audit: check commands ## Auditoría del estándar, pruebas, informe y comandos
	uv run python scripts/audit_repo.py

clean: ## Limpia cachés y artefactos
	rm -rf .pytest_cache .ruff_cache .mypy_cache dist build htmlcov .coverage
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
