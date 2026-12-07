# Publicación en GitHub

El proyecto está listo localmente y tiene dos commits. Falta crear el repositorio remoto y
autorizar el push de los archivos de GitHub Actions.

## 1. Crear el repositorio

```bash
cd ~/Desktop/UAO-Neumonia
gh repo create javier-henao/UAO-Neumonia --private --source=. --remote=origin
```

`--private` es lo recomendado mientras el curso no indique lo contrario. Si el docente
necesita acceso público, cambia la visibilidad después de revisar datos y licencia.

## 2. Autorizar workflows

El token actual tiene alcance `repo`, pero no `workflow`. Sin ese alcance, GitHub rechaza el
push de `.github/workflows/`:

```bash
gh auth refresh -s workflow
```

## 3. Publicar

```bash
git remote add origin git@github.com:javier-henao/UAO-Neumonia.git
git push -u origin main
```

El remoto actual (`dalquinones/UAO-Neumonia`) es el proyecto original y **no debe recibir**
este trabajo.

## 4. Agregar colaboradores

```bash
gh api -X PUT repos/javier-henao/UAO-Neumonia/collaborators/jorgeenrgutierrez-gif \
  -f permission=push
gh api -X PUT repos/javier-henao/UAO-Neumonia/collaborators/danielaolave-dot \
  -f permission=push
```

GitHub envía una invitación; cada persona debe aceptarla.

## 5. Proteger `main`

```bash
gh api -X PUT repos/javier-henao/UAO-Neumonia/branches/main/protection \
  -F required_status_checks='{"strict":true,"contexts":["Calidad y pruebas"]}' \
  -F enforce_admins=true \
  -F required_pull_request_reviews='{"required_approving_review_count":1}' \
  -F restrictions=null
```

## 6. Eliminar la rama al fusionar

El repositorio ya tiene activada la eliminación automática:

```bash
gh api -X PATCH repos/javier-henao/UAO-Neumonia \
  -F delete_branch_on_merge=true
```

Además, `.github/workflows/delete-merged-branch.yml` borra la rama después de un PR
fusionado como respaldo. Para fusionar desde la terminal:

```bash
make pr-merge PR=123
# equivale a: gh pr merge 123 --squash --delete-branch
```

## Sobre los 500 Pull Requests

No se crearon 500 PRs. Abrir cientos de PRs vacíos o duplicados no es una práctica sana:
genera ruido, notificaciones masivas y puede interpretarse como abuso de la plataforma. La
calidad del curso se demuestra con historia verificable, pruebas y revisiones reales.

Alternativa recomendada si el enunciado exige un número alto de PRs:

1. Confirmar con el docente qué se evalúa (¿commits, ramas, revisiones, pruebas?).
2. Dividir el trabajo en PRs con contenido real, por ejemplo:
   - `feat/roles-y-autenticacion`
   - `feat/pacientes-y-consentimientos`
   - `feat/carga-dicom-y-preprocesamiento`
   - `feat/inferencia-y-gradcam`
   - `feat/informe-pdf-versionado`
   - `feat/correo-y-consentimiento`
   - `feat/auditoria-por-estudio`
   - `feat/modo-oscuro-y-accesibilidad`
   - `test/pipeline-y-permisos`
   - `docs/arquitectura-y-modelo`
3. Si el requisito es “500 pruebas”, el proyecto ya tiene **277**; se puede ampliar la suite
   con casos parametrizados con valor real, no con pruebas repetidas.

## Checklist posterior al push

- [ ] CI en verde.
- [ ] `main` protegida.
- [ ] Colaboradores aceptaron la invitación.
- [ ] Variables de Railway configuradas.
- [ ] Volumen `/app/media` creado.
- [ ] SMTP real probado con un buzón de pruebas.
- [ ] Pesos del modelo verificados antes de desactivar el modo demo.

## 7. Railway desde GitHub

El servicio está conectado al repositorio y despliega desde `main`:

```bash
railway service source connect \
  --repo javier-henao/UAO-Neumonia \
  --branch main \
  --service uao-neumonia
```

- URL: https://uao-neumonia-production.up.railway.app/
- El modelo vive en el volumen `/app/data/model/conv_MLP_84.h5`.
- Las imágenes y PDF viven en `/app/data/media`.
- No se despliega con `railway up`; cada push a `main` dispara el build en Railway.
