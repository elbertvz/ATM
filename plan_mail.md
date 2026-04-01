# Plan: Migración de Email a Microsoft Graph API

**Fecha:** 2026-04-01  
**Rama activa:** `devmulti`  
**Objetivo:** Reemplazar el envío de correo por SMTP (`flask_mail`) con Microsoft Graph API usando OAuth2 (flujo _client credentials_), porque el servidor corporativo tiene deshabilitada la autenticación básica (Basic Auth) en Office 365.

---

## 1. Contexto y diagnóstico

### Entornos de trabajo

| Entorno | Sistema | Ejecución | Comandos Flask |
|---|---|---|---|
| **Desarrollo** | Windows 11 | Entorno virtual `.vatm` | `flask <cmd>` (con venv activo) |
| **Producción** | Ubuntu Server | Docker Compose | `docker compose exec atm-app flask <cmd>` |

> **Regla clave**: En producción nunca se usa `python script.py` ni `python -m flask`. Todo CLI pasa por el contenedor Docker.

### Estado actual del código

| Componente | Estado |
|---|---|
| `app.py` línea 118 | Importa `flask_mail.Mail` y `flask_mail.Message` |
| `app.py` líneas 164–173 | Configura Flask-Mail con variables de entorno SMTP |
| `app.py` líneas 245–282 | `send_email()` envía via SMTP en hilo de fondo |
| `app.py` líneas 1227–1261 | CLI `flask test-email` usa SMTP / `mail.send()` |
| `email_graph.py` | Módulo completo con `send_email_graph()` — **listo para usar** |
| `.env` (activo) | Gmail SMTP (`smtp.gmail.com`) — **no funciona en el servidor corporativo** |
| `.env` (comentado) | Office 365 SMTP (`smtp.office365.com`) — tampoco funciona con Basic Auth off |
| `.env` (comentado) | Credenciales Graph API (TENANT_ID, CLIENT_ID, CLIENT_SECRET) — **lo correcto** |
| `docker-compose.yml` | Pasa variables SMTP al contenedor, **NO pasa variables Graph API** |
| `requirements.txt` | `msal>=1.35.0` ya incluido, `Flask-Mail>=0.9.1` ya incluido |

### Por qué SMTP falla en el servidor corporativo

Microsoft deshabilitó por defecto la autenticación básica (usuario + contraseña) en Exchange Online para todos los tenants modernos. Aunque `smtp.office365.com:587` sigue existiendo, requiere _Modern Authentication_ (OAuth2) para conectarse — y Flask-Mail no soporta OAuth2. La única alternativa correcta es usar la **Microsoft Graph API**, que sí usa OAuth2 de forma nativa.

### Por qué Graph API es la solución correcta

- Usa OAuth2 con _client credentials flow_ (sin login interactivo de usuario).
- La app se autentica como _aplicación_ con `client_id` + `client_secret` + `tenant_id`.
- El endpoint `POST /v1.0/users/{sender}/sendMail` envía en nombre del buzón corporativo.
- `email_graph.py` ya implementa exactamente este flujo.

---

## 2. Requisitos previos: lo que IT debe configurar en Azure

> **Importante:** Sin acceso a Azure Portal, esta sección es la lista de lo que IT debe hacer (o confirmar que ya hizo) antes de continuar. Las credenciales comentadas en `.env` sugieren que el _App Registration_ **ya existe** — solo hay que verificar que los permisos estén correctos.

### 2.1 App Registration (Azure AD)

IT confirmó el **App Registration** en Azure AD (Entra ID). Datos provistos por IT el 2026-04-01:

| Campo | Valor |
|---|---|
| Tenant ID | `a37df560-abb8-41d4-a583-7f6164189cfa` |
| Client ID (Application ID) | `a8bf2818-8d21-40c4-8a28-28036db41dd5` |
| Client Secret (**nuevo**) | `Ro48Q~qmqexR2ISvc~lg..yuIT9JGTCMKo6eYc~B` |
| Sender mailbox | `tools-infinitecr@finplatechcr.com` |

> **El Client Secret cambió.** El `.env` tiene el valor anterior (`~ag8Q~...`) — debe actualizarse con el nuevo (`Ro48Q~...`) antes de cualquier prueba. El App Registration ya existe y está confirmado por IT.

### 2.2 Permisos de Microsoft Graph requeridos

En el App Registration, bajo **API permissions**, debe existir y tener _admin consent_ el siguiente permiso:

| API | Permiso | Tipo | Admin consent |
|---|---|---|---|
| Microsoft Graph | `Mail.Send` | **Application** (no Delegated) | **Sí (requerido)** |

> **Diferencia crítica entre tipos de permiso:**
> - **Delegated**: la app actúa _en nombre de un usuario logueado_. Requiere que el usuario inicie sesión.
> - **Application**: la app actúa sola, sin usuario. Es lo que se necesita para envíos automáticos desde el servidor. **Este es el tipo correcto.**

IT puede verificar esto en: Azure Portal → Entra ID → App registrations → `[nombre de la app]` → API permissions.

### 2.3 Política de acceso a buzón (recomendado por seguridad)

Con el permiso `Mail.Send` de tipo _Application_, la app técnicamente puede enviar como **cualquier usuario** del tenant. Para restringirla a solo `tools-infinitecr@finplatechcr.com`, IT puede aplicar una **Application Access Policy** desde Exchange Online PowerShell:

```powershell
# Ejecutar en Exchange Online PowerShell (IT)
# Primero crear un mail-enabled security group solo con el buzón remitente:
New-DistributionGroup -Name "ATM-Senders" -Members tools-infinitecr@finplatechcr.com -Type Security

# Luego aplicar la política restrictiva a la app:
New-ApplicationAccessPolicy `
    -AppId "a8bf2818-8d21-40c4-8a28-28036db41dd5" `
    -PolicyScopeGroupId "ATM-Senders" `
    -AccessRight RestrictAccess `
    -Description "Restringe la app ATM a enviar solo desde tools-infinitecr"
```

Esto es opcional pero recomendado. Sin esta política, la app podría (si fuera comprometida) enviar como cualquier empleado.

### 2.3b Datos SMTP provistos por IT (y por qué NO los usamos)

IT también compartió datos de SMTP:

| Campo | Valor |
|---|---|
| Servidor | `smtp.office365.com` |
| Puerto | `587` |
| Cifrado | STARTTLS |

**¿Por qué no usarlos?**

Existen dos formas de autenticarse contra `smtp.office365.com:587`:

| Método | ¿Funciona? | Requerimiento |
|---|---|---|
| Basic Auth (usuario + contraseña) | **No** — deshabilitado en el tenant | Nada adicional |
| OAuth2 / Modern Auth | **Sí** — pero complejo | Token OAuth2 + librería compatible |

Flask-Mail **no soporta OAuth2 en SMTP** — solo Basic Auth. Para usar `smtp.office365.com` con OAuth2 habría que cambiar de librería (por ejemplo, `exchangelib` o implementar manualmente el flujo SMTP+XOAUTH2), lo que es significativamente más complejo.

La **Graph API con las mismas credenciales Azure** (`client_id` + `client_secret` + `tenant_id`) logra exactamente lo mismo — enviar correo desde `tools-infinitecr@finplatechcr.com` — con una llamada HTTP simple y sin cambiar la librería de envío. Es la ruta correcta.

> En resumen: los datos SMTP los guarda IT por si se necesitan en otra herramienta. Para esta app, **Graph API es la solución**.

### 2.4 Verificación por parte de IT

Estado tras comunicación con IT el 2026-04-01:
- [x] App Registration existe con Client ID = `a8bf2818-8d21-40c4-8a28-28036db41dd5` ✅ confirmado
- [x] Client Secret nuevo provisto (`Ro48Q~...`) — actualizar `.env` antes de probar
- [ ] El permiso `Mail.Send` (Application) tiene **Admin consent** = pendiente confirmar
- [ ] El buzón `tools-infinitecr@finplatechcr.com` es una cuenta activa de Exchange Online (no solo Azure AD — debe tener licencia de Exchange) — pendiente confirmar
- [ ] (Opcional) La Application Access Policy fue configurada

---

## 3. Evaluación de `email_graph.py`

El archivo ya existe y está bien estructurado. Análisis de cada parte:

### 3.1 Lo que está correcto y completo

- **Singleton MSAL**: `_get_msal_app()` crea el `ConfidentialClientApplication` una sola vez (lazy init). Correcto.
- **Adquisición de token**: `acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])` — scope correcto para client credentials flow.
- **Manejo de error de token**: Si falla, lanza `RuntimeError` con el mensaje de Azure. Correcto.
- **Endpoint correcto**: `POST https://graph.microsoft.com/v1.0/users/{sender}/sendMail` — envía en nombre del buzón especificado.
- **`saveToSentItems: True`**: Guarda el correo en "Enviados" del buzón remitente. Útil para auditoría.
- **CC separado de To**: A diferencia del `send_email()` actual en `app.py` (que mezcla CC en `recipients`), la versión Graph API maneja `toRecipients` y `ccRecipients` como campos separados. Más correcto.
- **Attachments con base64**: Los adjuntos se leen como bytes y se codifican en base64. Correcto para la Graph API. El `app.py` actual hardcodea `'text/plain'` para todos los adjuntos, lo cual es incorrecto para archivos DOCX o CSV.
- **Timeout de 30s**: Razonable para una llamada HTTP.

### 3.2 Una diferencia de comportamiento a tener en cuenta (no es un bug)

En `app.py`, `send_email()` corre en un **hilo de fondo** (línea 282), para no bloquear la respuesta HTTP. `send_email_graph()` es **síncrono** — devuelve solo cuando el correo fue enviado o falló.

Al integrar, se mantiene el threading en `send_email()` — solo se reemplaza el cuerpo que llama a `mail.send()`. El threading existente ya cubre esto.

### 3.3 Variable `MAIL_SENDER_ADDRESS` vs `MAIL_DEFAULT_SENDER`

`email_graph.py` lee `os.environ["MAIL_SENDER_ADDRESS"]`.  
`app.py` usa `app.config['MAIL_DEFAULT_SENDER']` que viene de `os.getenv('MAIL_DEFAULT_SENDER')`.

Son variables distintas pero el `.env` comentado ya tiene `MAIL_SENDER_ADDRESS`. Se deja `email_graph.py` como está y se agrega la variable al `.env` y al `docker-compose.yml` (ver sección 4.1 y 4.4).

---

## 4. Cambios necesarios en el código

> Los cambios son mínimos porque `email_graph.py` ya existe y está funcional.

### 4.1 `.env` — Activar credenciales Graph API

**Acción**: Comentar el bloque Gmail SMTP y descomentar el bloque Graph API.

```dotenv
# ANTES (activo ahora — comentar todo esto):
# MAIL_SERVER=smtp.gmail.com
# MAIL_USE_TLS=True
# MAIL_USERNAME=elbertvillarreal@gmail.com
# MAIL_PASSWORD=blcb rmdh ymab ziwp
# MAIL_DEFAULT_SENDER=elbertvillarreal@gmail.com

# DESPUÉS (dejar activo):
AZURE_TENANT_ID=a37df560-abb8-41d4-a583-7f6164189cfa
AZURE_CLIENT_ID=a8bf2818-8d21-40c4-8a28-28036db41dd5
AZURE_CLIENT_SECRET=Ro48Q~qmqexR2ISvc~lg..yuIT9JGTCMKo6eYc~B
MAIL_SENDER_ADDRESS=tools-infinitecr@finplatechcr.com
MAIL_DEFAULT_SENDER=tools-infinitecr@finplatechcr.com
```

> `MAIL_DEFAULT_SENDER` se mantiene porque `app.py` línea 169 lo lee para la configuración de Flask-Mail. Si Flask-Mail se elimina en el futuro, esta variable también puede eliminarse.

### 4.2 `app.py` — Reemplazar el cuerpo de `send_email()`

**Archivo**: `app.py`  
**Ubicación**: líneas 118 y 131–132 (imports) + líneas 245–282 (función `send_email`)

**Cambio 1 — Activar el import de `email_graph`** (línea 132, ya existe pero comentado):
```python
# Quitar el comentario de esta línea:
from email_graph import send_email_graph as _graph_send
```

**Cambio 2 — Reemplazar el cuerpo de `send_email()`**:

El cuerpo actual (SMTP con `mail.send(msg)`) se reemplaza por una llamada a `_graph_send()`, manteniendo el threading existente:

```python
def send_email(to, subject, template, cc=None, attachments=None):
    """Send email via Microsoft Graph API in a background thread."""

    def _send_async():
        try:
            _graph_send(
                to=to,
                subject=subject,
                html_body=template,
                cc=cc or [],
                attachments=attachments or [],
            )
        except Exception as e:
            print(f"Error sending email via Graph API: {e}")

    threading.Thread(target=_send_async, daemon=True).start()
```

> `daemon=True` es importante: el hilo muere si el proceso Flask muere, evitando que el servidor quede colgado esperando hilos de email.

**Cambio 3 — Flask-Mail (opcional, para limpieza futura)**:

Las líneas de configuración de Flask-Mail (164–173) y la instancia `mail = Mail(app)` pueden comentarse o eliminarse eventualmente. No son bloqueantes: `Mail(app)` no falla al inicializar aunque falten las credenciales SMTP — solo falla al intentar enviar.

### 4.3 `app.py` — Nuevo CLI `flask test-email-graph` (requerido)

Este comando reemplaza funcionalmente a `flask test-email` para el nuevo sistema. Es **la herramienta principal de validación** — se usa después de cualquier cambio que afecte el envío de correo.

Agregar en `app.py` junto a los otros comandos CLI (después del bloque de `flask test-email`):

```python
@app.cli.command('test-email-graph')
@click.argument('to')
def test_email_graph_cli(to):
    """Send a test email via Microsoft Graph API to verify OAuth2 configuration.

    Usage:\n
        flask test-email-graph recipient@example.com
    """
    tenant_id = os.getenv('AZURE_TENANT_ID', 'NOT SET')
    client_id = os.getenv('AZURE_CLIENT_ID', 'NOT SET')
    sender    = os.getenv('MAIL_SENDER_ADDRESS', 'NOT SET')
    secret_ok = 'SET' if os.getenv('AZURE_CLIENT_SECRET') else 'NOT SET'

    click.echo(f"Tenant ID   : {tenant_id}")
    click.echo(f"Client ID   : {client_id}")
    click.echo(f"Sender      : {sender}")
    click.echo(f"Secret      : {secret_ok}")
    click.echo(f"To          : {to}")
    click.echo("Sending via Graph API...")

    try:
        from email_graph import send_email_graph
        send_email_graph(
            to=to,
            subject="[ATM] Test email — Graph API OK",
            html_body=(
                "<h2>Audio-to-Minutes — Graph API Test</h2>"
                "<p>Si recibes este correo, la configuración de Microsoft Graph API funciona correctamente.</p>"
                f"<p><small>Tenant: {tenant_id} | Sender: {sender}</small></p>"
            ),
        )
        click.echo("Email sent successfully.")
    except Exception as e:
        click.echo(f"ERROR sending email: {e}", err=True)
        raise SystemExit(1)
```

> El comando imprime la configuración activa (sin mostrar el secret) antes de intentar el envío, lo que facilita diagnosticar si hay variables de entorno faltantes.

### 4.4 `docker-compose.yml` — Agregar variables Graph API

**Problema**: `docker-compose.yml` actualmente solo pasa las variables SMTP al contenedor. Las variables de Graph API no llegarán al contenedor aunque estén en el `.env` del host.

**Acción**: Agregar las cuatro variables nuevas en la sección `environment` del servicio `atm-app`, y comentar (o eliminar) las variables SMTP que ya no se usan:

```yaml
services:
  atm-app:
    # ... resto de la configuración sin cambios ...
    environment:
      - FLASK_APP=app.py
      - FLASK_ENV=production
      # SMTP (desactivado — Basic Auth está off en Office 365)
      # - MAIL_SERVER=${MAIL_SERVER}
      # - MAIL_PORT=${MAIL_PORT}
      # - MAIL_USE_TLS=${MAIL_USE_TLS}
      # - MAIL_USERNAME=${MAIL_USERNAME}
      # - MAIL_PASSWORD=${MAIL_PASSWORD}
      # - MAIL_DEFAULT_SENDER=${MAIL_DEFAULT_SENDER}
      # Microsoft Graph API (OAuth2) — reemplaza SMTP
      - AZURE_TENANT_ID=${AZURE_TENANT_ID}
      - AZURE_CLIENT_ID=${AZURE_CLIENT_ID}
      - AZURE_CLIENT_SECRET=${AZURE_CLIENT_SECRET}
      - MAIL_SENDER_ADDRESS=${MAIL_SENDER_ADDRESS}
      - MAIL_DEFAULT_SENDER=${MAIL_DEFAULT_SENDER}
```

> Docker Compose lee las variables del archivo `.env` del mismo directorio y las interpola con `${VAR}`. El `.env` del servidor ya tendrá las credenciales descomentadas después del paso 4.1. **Si esta sección `environment` no se actualiza, el contenedor arrancará sin las credenciales y Graph API fallará.**

---

## 5. Dependencias

| Paquete | Ya en `requirements.txt` | Notas |
|---|---|---|
| `msal>=1.35.0` | Sí (línea 34) | Librería oficial de Microsoft para OAuth2/MSAL |
| `requests>=2.31.0` | Sí (líneas 22 y 35) | Para las llamadas HTTP a Graph API |
| `Flask-Mail>=0.9.1` | Sí (línea 33) | Puede dejarse o eliminarse — no se usa en el nuevo flujo |

**No se necesita instalar nada nuevo.** `msal` ya está en `requirements.txt` y el Dockerfile lo instala en el build. No hace falta verificar manualmente en el servidor — si el contenedor buildea sin errores, `msal` está disponible.

---

## 6. Cómo ejecutar los comandos CLI

Todos los tests y operaciones de mantenimiento se hacen a través de los comandos `flask` registrados en `app.py`. La sintaxis varía según el entorno:

### Windows (desarrollo) — venv activo

```bash
# Activar entorno virtual (si no está activo)
source .vatm/Scripts/activate

# Probar Graph API
flask test-email-graph evillarreal@infinite.com

# Otros CLIs existentes
flask test-email evillarreal@gmail.com
flask confirm-user usuario@infinite.com
flask reset-password usuario@infinite.com
```

### Ubuntu (producción) — Docker Compose

```bash
# Probar Graph API dentro del contenedor
docker compose exec atm-app flask test-email-graph evillarreal@infinite.com

# Ver variables de entorno activas en el contenedor (diagnóstico)
docker compose exec atm-app env | grep -E "AZURE|MAIL"

# Otros CLIs existentes en Docker
docker compose exec atm-app flask confirm-user usuario@infinite.com
docker compose exec atm-app flask reset-password usuario@infinite.com

# Ver logs del contenedor en tiempo real
docker compose logs -f atm-app
```

> En producción, `docker compose exec atm-app flask <cmd>` es el único método correcto. No existe venv en el servidor — todo corre dentro del contenedor.

---

## 7. Plan de pruebas

### 7.1 Workflow de validación (después de cualquier cambio al sistema de email)

Cada vez que se modifique `email_graph.py`, `app.py` (sección de email), `.env`, o `docker-compose.yml`, ejecutar:

**En desarrollo (Windows):**
```bash
flask test-email-graph evillarreal@infinite.com
```

**En producción (Ubuntu + Docker):**
```bash
docker compose exec atm-app flask test-email-graph evillarreal@infinite.com
```

Verificar:
1. El output en consola muestra las variables correctas (tenant, client_id, sender).
2. El correo llega al destinatario.
3. El correo aparece en la carpeta "Enviados" de `tools-infinitecr@finplatechcr.com`.

### 7.2 Prueba de variables de entorno (antes de enviar)

Antes de ejecutar `test-email-graph`, confirmar que las variables están cargadas:

**Windows:**
```bash
# Con venv activo
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print(os.getenv('AZURE_TENANT_ID', 'NOT SET'))"
```

**Docker:**
```bash
docker compose exec atm-app env | grep -E "AZURE|MAIL"
```

Si alguna variable aparece como vacía o `NOT SET`, el problema es en `.env` o en `docker-compose.yml` (sección `environment`), no en el código.

### 7.3 Casos a verificar

- [ ] Envío básico (solo `to`, sin CC ni adjuntos) — via `flask test-email-graph`
- [ ] Envío con CC — registrar un usuario nuevo en la app (el flujo real envía CC al admin)
- [ ] Envío con adjuntos — completar un proceso de transcripción corto
- [ ] Error de token — cambiar `AZURE_CLIENT_SECRET` por un valor incorrecto, verificar que loggea el error sin crashear Flask
- [ ] Archivo adjunto grande > 20 MB — el límite ya existe en `app.py` línea 366, debe enviar sin adjunto y con link de descarga
- [ ] Variables faltantes — eliminar `AZURE_TENANT_ID` del `.env`, verificar mensaje de error claro

---

## 8. Consideraciones de seguridad

- **No commitear `.env` con credenciales activas**. Verificar con `git check-ignore -v .env` que está en `.gitignore`.
- **El Client Secret tiene fecha de expiración** en Azure. Preguntar a IT cuándo vence. Al vencer, habrá que regenerarlo en Azure y actualizar el `.env` del servidor y reiniciar el contenedor.
- **El secret es sensitivo** — con client_id + tenant_id + client_secret, cualquiera puede enviar correos como `tools-infinitecr@finplatechcr.com`. Tratar como contraseña.
- **Application Access Policy** (sección 2.3) limita el radio de daño si las credenciales son comprometidas.
- **Docker Compose y `.env`**: El archivo `.env` del servidor nunca debe estar en el repo. La forma correcta de gestionar secretos en producción es tenerlo solo en el servidor con permisos restringidos (`chmod 600 .env`).

---

## 9. Orden de ejecución recomendado

```
[ ] Paso 0:  Confirmar con IT: permiso Mail.Send (Application) con Admin Consent en Azure
[ ] Paso 1:  Actualizar .env — comentar Gmail/SMTP, descomentar Graph API
[ ] Paso 2:  Actualizar docker-compose.yml — reemplazar vars SMTP por vars Graph API
[ ] Paso 3:  Agregar CLI flask test-email-graph en app.py (sección 4.3)
[ ] Paso 4:  Descomentar import de email_graph en app.py (línea 132)
[ ] Paso 5:  Reemplazar cuerpo de send_email() en app.py (sección 4.2)

--- VALIDAR EN WINDOWS ---
[ ] Paso 6:  Activar venv: source .vatm/Scripts/activate
[ ] Paso 7:  flask test-email-graph evillarreal@infinite.com
[ ] Paso 8:  Verificar recepción y carpeta "Enviados" de tools-infinitecr
[ ] Paso 9:  Probar registro de usuario real (envío de confirmación)
[ ] Paso 10: Probar proceso completo de transcripción (envío de resultado)

--- COMMIT Y DEPLOY ---
[ ] Paso 11: git add + git commit (formato: CLAUDE: ...)
[ ] Paso 12: Copiar .env actualizado al servidor Ubuntu (no se hace via git)
[ ] Paso 13: En Ubuntu: docker compose down && docker compose up --build -d

--- VALIDAR EN PRODUCCIÓN ---
[ ] Paso 14: docker compose exec atm-app flask test-email-graph evillarreal@infinite.com
[ ] Paso 15: docker compose logs -f atm-app (verificar no hay errores al iniciar)
[ ] Paso 16: Prueba de registro de usuario real desde el servidor

--- OPCIONAL ---
[ ] Paso 17: Eliminar configuración Flask-Mail de app.py (imports + config + instancia mail)
[ ] Paso 18: Pedir a IT que configure Application Access Policy (sección 2.3)
```

---

## 10. Rollback

Si algo falla en producción:

**Rollback rápido (sin rebuild):**
```bash
# En el servidor Ubuntu — editar .env y revertir variables
# Luego reiniciar sin rebuild:
docker compose restart atm-app
```

**Rollback completo:**
1. Revertir `.env` del servidor (comentar Graph API, descomentar SMTP).
2. Revertir `docker-compose.yml` (variables SMTP).
3. Revertir `app.py` (comentar import de `email_graph`, restaurar `send_email()` original).
4. `docker compose down && docker compose up --build -d`

> Nota: SMTP (Gmail o Office 365 Basic Auth) tampoco funciona en el servidor corporativo — ese es el problema original. El rollback real es a "sin envío de correo" hasta resolver Graph API.

---

## Resumen ejecutivo

`email_graph.py` está **prácticamente listo**. Los cambios de código son mínimos:

1. **`.env`**: Comentar Gmail, descomentar Graph API (3 variables nuevas).
2. **`docker-compose.yml`**: Reemplazar variables SMTP por variables Graph API en `environment`.
3. **`app.py` línea 132**: Descomentar el import de `email_graph` (ya existe, solo está comentado).
4. **`app.py` función `send_email()`**: Reemplazar el cuerpo SMTP por llamada a `_graph_send()` (~15 líneas).
5. **`app.py` CLI**: Agregar `flask test-email-graph` como herramienta de validación permanente.

El único bloqueante externo es confirmar con IT que el **permiso `Mail.Send` (Application) tiene Admin Consent** en el Azure App Registration. Sin eso, el token se adquiere pero el endpoint devuelve 403.
