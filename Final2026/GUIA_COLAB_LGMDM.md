# Levantar LGMDM en Google Colab

Esta guía explica cómo usar [Colab_LGMDM.ipynb](./Colab_LGMDM.ipynb) para iniciar el frontend y el backend de LGMDM desde Google Colab.

## Antes de empezar

- Usa una cuenta de Google con acceso a Google Colab.
- El cuaderno usa CPU por defecto. GPU es opcional.
- La sesión de Colab es temporal: al desconectarse o reiniciarse se borran archivos, usuarios, jobs y audios.
- El enlace de Cloudflare Quick Tunnel es público. Comparte el enlace solo con personas autorizadas.
- La autenticación debe permanecer activa (`AUTH_DISABLED=0`).
- No subas secretos, tokens, contraseñas ni audios sensibles al cuaderno.

## 1. Abrir el cuaderno

1. Sube [Colab_LGMDM.ipynb](./Colab_LGMDM.ipynb) a Google Colab.
2. En Colab, abre **Runtime → Change runtime type**.
3. Elige CPU. GPU es opcional y no es necesaria para iniciar la aplicación.
4. Guarda el cuaderno en Google Drive si quieres conservarlo.

## 2. Revisar el origen del código

La primera celda de código usa:

```python
REPO_URL = "https://github.com/strumiaf5-del/Final2027.git"
BRANCH = "main"
```

- Para usar otro repositorio, cambia `REPO_URL`.
- Para usar otra rama, cambia `BRANCH`.
- Si el repositorio es público, el clone se hace sin credenciales.
- Si el repositorio es privado, el cuaderno solicita un token de GitHub de forma oculta.
- El token no se imprime ni se guarda en la URL remota.

Después del clone, la ruta esperada es:

```text
/content/Final2027/Final2026
```

Dentro deben existir:

```text
Final2026/backend/app.py
Final2026/frontend/package.json
```

Si el repositorio cambia de estructura, modifica `CLONE_DIR` o `PROJECT_DIR` en la celda de clone.

## 3. Instalar dependencias

Ejecuta la celda de instalación. El cuaderno:

1. Instala FFmpeg, Git y curl con `apt-get`.
2. Descarga `cloudflared` para la arquitectura de Colab.
3. Descarga Node.js 20 en `/content/node` porque Colab puede traer una versión incompatible con el frontend.
4. Instala las dependencias de Python desde `backend/requirements.txt`.
5. Ejecuta `npm ci` dentro de `frontend`.

La instalación puede tardar varios minutos. Las dependencias de stems y separación de audio son las más pesadas.

## 4. Configurar autenticación

Ejecuta la celda de configuración. Pedirá:

- Email del administrador.
- Contraseña del administrador, con mínimo 12 caracteres.

La contraseña se solicita con entrada oculta. El cuaderno:

- Genera un `JWT_SECRET` aleatorio.
- Configura `AUTH_DISABLED=0`.
- Configura `ADMIN_EMAIL` y `ADMIN_PASSWORD`.
- Crea directorios temporales en `/content/lgmdm-data`.
- Configura usuarios, jobs, uploads, procesados, stems, referencias y previews.

El JWT y la contraseña no se muestran. Guarda la contraseña del admin en un gestor seguro; no se puede recuperar del notebook.

## 5. Iniciar backend y frontend

Ejecuta la celda “Iniciar y comprobar los servicios”.

El backend se inicia en:

```text
http://127.0.0.1:8000
```

El frontend Vite se inicia en:

```text
http://127.0.0.1:5173
```

Vite reenvía las rutas REST y WebSocket al backend:

- `/api`
- `/auth`
- `/preview`
- `/jobs`
- `/projects`
- `/ws`

La celda espera a que `/health` responda y luego comprueba el frontend.

## 6. Abrir el enlace público

Ejecuta la celda del túnel. Cloudflare Quick Tunnel crea un enlace parecido a:

```text
https://nombre-aleatorio.trycloudflare.com
```

El enlace se muestra como botón/enlace. Ábrelo en el navegador y inicia sesión con:

- Email configurado en la celda de autenticación.
- Contraseña configurada en la celda de autenticación.

El túnel publica solo el frontend. El backend queda en localhost dentro de Colab.

## 7. Usar la aplicación

- Mantén abierta la pestaña de Colab.
- Mantén activa la sesión de Colab.
- No cierres la ejecución mientras uses el enlace.
- El enlace de Cloudflare puede cambiar si reinicias el túnel.
- El enlace es público; no lo compartas con personas no autorizadas.
- No subas archivos sensibles porque el túnel es público.

## 8. Detener servicios

Ejecuta la celda “Detener los servicios” al terminar.

La celda:

- Detiene Cloudflare.
- Detiene Vite.
- Detiene Uvicorn.
- Cierra los archivos de log.

Si reinicias Colab, vuelve a ejecutar las celdas desde el principio.

## Logs

Los logs se escriben en:

```text
/content/lgmdm-backend.log
/content/lgmdm-frontend.log
/content/lgmdm-cloudflared.log
```

Para verlos desde una celda:

```python
from pathlib import Path
for path in (
    Path("/content/lgmdm-backend.log"),
    Path("/content/lgmdm-frontend.log"),
    Path("/content/lgmdm-cloudflared.log"),
):
    print(f"\n--- {path.name} ---")
    print(path.read_text(encoding="utf-8", errors="replace")[-6000:])
```

## Problemas frecuentes

### El clone falla

- Verifica `REPO_URL` y `BRANCH`.
- Si el repo es privado, ingresa un token con permiso de lectura.
- Si el repo es público y falla, revisa el texto del error de Git.

### No encuentra `backend/app.py` o `frontend/package.json`

La estructura del repositorio cambió. Revisa `CLONE_DIR` y `PROJECT_DIR`. La ruta esperada después del clone es:

```text
/content/Final2027/Final2026
```

### El backend no responde `/health`

Abre `/content/lgmdm-backend.log`. Los errores habituales son:

- Falta `JWT_SECRET`.
- Falta `ADMIN_PASSWORD`.
- Falta una dependencia de Python.
- Una dependencia de audio no pudo importar.
- El puerto 8000 ya está ocupado.

### El frontend no responde

Abre `/content/lgmdm-frontend.log`. Comprueba:

- Node.js está en el `PATH`.
- `npm ci` terminó correctamente.
- El puerto 5173 está libre.
- `VITE_BACKEND_TARGET=http://127.0.0.1:8000`.

### Cloudflare no devuelve enlace

Abre `/content/lgmdm-cloudflared.log`. Comprueba:

- `cloudflared` se descargó correctamente.
- El puerto 5173 responde.
- La red de Colab permite la conexión a Cloudflare.
- El Quick Tunnel no fue bloqueado temporalmente.

### No puedo iniciar sesión

- Confirma que `AUTH_DISABLED=0`.
- Usa el email exacto configurado.
- Usa la contraseña configurada.
- Si reinicias Colab, el admin y la DB de usuarios se recrean con la nueva configuración.

### La sesión se desconectó

Colab puede matar procesos al desconectar. Reinicia el runtime y ejecuta las celdas desde el principio. Los datos temporales de `/content/lgmdm-data` pueden desaparecer.

## Limitaciones

- No es un despliegue de producción.
- El Quick Tunnel de Cloudflare es público.
- Los procesos viven dentro de Colab.
- Los datos temporales no sobreviven a reinicios.
- La instalación completa puede tardar.
- Separación de stems y procesamiento pesado pueden ser lentos en CPU.
- GPU no está configurada automáticamente para todas las dependencias.
