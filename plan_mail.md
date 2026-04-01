# Plan: Migración de Email a Microsoft Graph API

**Fecha:** 2026-04-01  
**Rama activa:** `devmulti`  
**Objetivo:** Reemplazar el envío de correo por SMTP (`flask_mail`) con Microsoft Graph API usando OAuth2 (flujo _client credentials_), porque el servidor corporativo tiene deshabilitada la autenticación básica (Basic Auth) en Office 365.

---

## 1. Contexto y diagnóstico

### Estado actual

| Componente | Estado |
|---|---|
| `app.py` línea 118 | Importa `flask_mail.Mail` y `flask_mail.Message` |
| `app.py` líneas 164–173 | Configura Flask-Mail con variables de entorno SMTP |
| `app.py` líneas 245–282 | `send_email()` envía via SMTP en hilo de fondo |
| `email_graph.py` | Módulo completo con `send_email_graph()` — **listo para usar, no requiere cambios mayores** |
| `.env` (activo) | Gmail SMTP (`smtp.gmail.com`) — **no funciona en el servidor corporativo** |
| `.env` (comentado) | Office 365 SMTP (`smtp.office365.com`) — tampoco funcionará si Basic Auth está off |
| `.env` (comentado) | Credenciales Graph API (TENANT_ID, CLIENT_ID, CLIENT_SECRET) — **esto es lo correcto** |
| `requirements.txt` | `msal>=1.35.0` ya incluido, `Flask-Mail>=0.9.1` ya incluido |

### Por qué SMTP falla en el servidor corporativo

Microsoft deshabilitó por defecto la autenticación básica (usuario + contraseña) en Exchange Online para todos los tenants modernos. Aunque `smtp.office365.com:587` sigue existiendo, requiere _Modern Authentication_ (OAuth2) para conectarse — y Flask-Mail no soporta OAuth2. La única alternativa correcta sin cambiar de librería es usar la **Microsoft Graph API**, que sí usa OAuth2 de forma nativa.

### Por qué Graph API es la solución correcta

- Usa OAuth2 con _client credentials flow_ (sin necesidad de login interactivo de usuario).
- La app se autentica como _aplicación_ (no como usuario), usando `client_id` + `client_secret` + `tenant_id`.
- El endpoint `POST /v1.0/users/{sender}/sendMail` envía en nombre del buzón corporativo.
- `email_graph.py` ya implementa exactamente este flujo.

---

## 2. Requisitos previos: lo que IT debe configurar en Azure

> **Importante:** Tú no tienes acceso a Azure Portal. Esta sección es la lista de lo que IT debe hacer (o confirmar que ya hizo) antes de continuar. Las credenciales que tienes comentadas en `.env` sugieren que el _App Registration_ **ya existe** — solo hay que verificar que los permisos estén correctos.

### 2.1 App Registration (Azure AD)

IT debe tener o crear un **App Registration** en Azure AD (Entra ID) con los siguientes datos (ya los tienes en `.env`):

| Campo | Valor en `.env` |
|---|---|
| Tenant ID | `a37df560-abb8-41d4-a583-7f6164189cfa` |
| Client ID (Application ID) | `a8bf2818-8d21-40c4-8a28-28036db41dd5` |
| Client Secret | `~ag8Q~fXhywhZa8w7EZyxaNQW48zzvd1izVCOcJK` |
| Sender mailbox | `tools-infinitecr@finplatechcr.com` |

### 2.2 Permisos de Microsoft Graph requeridos

En el App Registration, bajo **API permissions**, debe existir y tener _admin consent_ el siguiente permiso:

| API | Permiso | Tipo | Admin consent |
|---|---|---|---|
| Microsoft Graph | `Mail.Send` | **Application** (no Delegated) | **Sí (requerido)** |

> **Diferencia crítica entre tipos de permiso:**
> - **Delegated**: la app actúa _en nombre de un usuario logueado_. Requiere que el usuario inicie sesión.
> - **Application**: la app actúa sola, sin usuario. Es lo que necesitamos para envíos automáticos desde el servidor. **Este es el tipo correcto.**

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

### 2.4 Verificación por parte de IT

Pedir a IT que confirme:
- [ ] App Registration existe con Client ID = `a8bf2818-8d21-40c4-8a28-28036db41dd5`
- [ ] El Client Secret sigue vigente (los secrets tienen fecha de expiración en Azure)
- [ ] El permiso `Mail.Send` (Application) tiene **Admin consent** = ✅ Granted
- [ ] El buzón `tools-infinitecr@finplatechcr.com` es una cuenta activa de Exchange Online (no solo Azure AD — debe tener licencia de Exchange)
- [ ] (Opcional) La Application Access Policy fue configurada

---

## 3. Evaluación de `email_graph.py`

El archivo ya existe y está bien estructurado. A continuación el análisis de cada parte:

### 3.1 Lo que está correcto y completo

- **Singleton MSAL**: `_get_msal_app()` crea el `ConfidentialClientApplication` una sola vez (lazy init). Correcto.
- **Adquisición de token**: `_get_msal_app().acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])` — este es exactamente el scope correcto para client credentials flow.
- **Manejo de error de token**: Si falla, lanza `RuntimeError` con el mensaje de Azure. Correcto.
- **Endpoint correcto**: `POST https://graph.microsoft.com/v1.0/users/{sender}/sendMail` — este endpoint envía en nombre del buzón especificado.
- **`saveToSentItems: True`**: Guarda el correo en la carpeta "Enviados" del buzón remitente. Útil para auditoría.
- **CC separado de To**: A diferencia del `send_email()` actual en `app.py` (que mezcla CC en `recipients`), la versión Graph API maneja `toRecipients` y `ccRecipients` como campos separados. Esto es **más correcto**.
- **Attachments con base64**: Los adjuntos se leen como bytes y se codifican en base64. Correcto para la Graph API. Además, el `app.py` actual hardcodea `'text/plain'` para todos los adjuntos, lo cual es incorrecto para archivos DOCX o CSV.
- **Timeout de 30s**: Razonable para una llamada HTTP.

### 3.2 Una diferencia de comportamiento a tener en cuenta (no es un bug)

En `app.py`, `send_email()` corre en un **hilo de fondo** (línea 282: `threading.Thread(...).start()`), para no bloquear la respuesta HTTP al usuario. `send_email_graph()` en cambio es **síncrono** — devuelve control solo cuando el correo fue enviado o falló.

Al integrar en `app.py`, se deberá mantener el threading en la función `send_email()` — simplemente reemplazar el cuerpo que llama a `mail.send(msg)` por una llamada a `send_email_graph(...)`. El threading existente en `app.py` ya cubre esto.

### 3.3 Variable de entorno `MAIL_SENDER_ADDRESS` vs `MAIL_DEFAULT_SENDER`

`email_graph.py` lee `os.environ["MAIL_SENDER_ADDRESS"]` (línea 70).  
`app.py` usa `app.config['MAIL_DEFAULT_SENDER']` que viene de `os.getenv('MAIL_DEFAULT_SENDER')`.

Son variables distintas. En `.env`, el Graph API block ya tiene `MAIL_SENDER_ADDRESS`. En la implementación habrá que decidir si:
- **Opción A**: Agregar `MAIL_SENDER_ADDRESS` al `.env` (ya está comentado allí) y dejar `email_graph.py` como está.
- **Opción B**: Hacer que `email_graph.py` lea `MAIL_DEFAULT_SENDER` como fallback también.

**Recomendación: Opción A** — más simple, menos cambios.

---

## 4. Cambios necesarios en el código

> Los cambios son mínimos porque `email_graph.py` ya existe y está funcional.

### 4.1 `.env` — Activar credenciales Graph API

**Acción**: Comentar el bloque Gmail SMTP y descomentar el bloque Graph API.

```dotenv
# ANTES (activo ahora):
MAIL_SERVER=smtp.gmail.com
MAIL_USE_TLS=True
MAIL_USERNAME=elbertvillarreal@gmail.com
MAIL_PASSWORD=blcb rmdh ymab ziwp
MAIL_DEFAULT_SENDER=elbertvillarreal@gmail.com

# DESPUÉS (dejar solo esto activo):
AZURE_TENANT_ID=a37df560-abb8-41d4-a583-7f6164189cfa
AZURE_CLIENT_ID=a8bf2818-8d21-40c4-8a28-28036db41dd5
AZURE_CLIENT_SECRET=~ag8Q~fXhywhZa8w7EZyxaNQW48zzvd1izVCOcJK
MAIL_SENDER_ADDRESS=tools-infinitecr@finplatechcr.com
MAIL_DEFAULT_SENDER=tools-infinitecr@finplatechcr.com
```

> Mantener `MAIL_DEFAULT_SENDER` porque `app.py` lo usa en la configuración de Flask-Mail (línea 169) aunque Flask-Mail quede desactivado. Si Flask-Mail se elimina completamente en el futuro, esta variable también puede eliminarse.

### 4.2 `app.py` — Reemplazar el cuerpo de `send_email()`

**Archivo**: `app.py`  
**Ubicación**: líneas 118 y 131–132 (imports) + líneas 245–282 (función `send_email`)

**Cambio 1 — Activar el import de `email_graph`** (línea 132, ya existe pero comentado):
```python
# Quitar el comentario de esta línea:
from email_graph import send_email_graph as _graph_send
```

**Cambio 2 — Reemplazar el cuerpo de `send_email()`**:

El cuerpo actual (SMTP con `mail.send(msg)`) debe reemplazarse por una llamada a `_graph_send()`, manteniendo el threading existente:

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

Las líneas de configuración de Flask-Mail (164–173) y la instancia `mail = Mail(app)` (173) pueden comentarse o eliminarse. El comando CLI `flask test-email` (línea 1227) también usa `mail.send()` directamente — ese comando habrá que actualizar o crear uno nuevo para Graph API.

> **No es bloqueante**: Flask-Mail puede permanecer inactivo (configurado pero no usado en `send_email()`). No causa errores aunque las credenciales SMTP estén ausentes, porque `Mail(app)` solo falla al intentar enviar, no al inicializar.

### 4.3 Nuevo comando CLI `flask test-email-graph` (recomendado)

Para poder probar el envío sin usar la UI, se puede agregar un comando CLI similar al existente `flask test-email` pero que use Graph API. Esto es útil para verificar que las credenciales funcionan en el servidor.

---

## 5. Dependencias

| Paquete | Ya en `requirements.txt` | Notas |
|---|---|---|
| `msal>=1.35.0` | Sí (línea 34) | Librería oficial de Microsoft para OAuth2/MSAL |
| `requests>=2.31.0` | Sí (líneas 22 y 35) | Para las llamadas HTTP a Graph API |
| `Flask-Mail>=0.9.1` | Sí (línea 33) | Puede dejarse o eliminarse según decisión |

**No se necesita instalar nada nuevo.** Solo confirmar que `msal` está instalado en el entorno virtual del servidor:

```bash
# En el servidor, con el venv activado:
pip show msal
```

Si no está: `pip install msal`

---

## 6. Plan de pruebas

### 6.1 Prueba local (antes de subir al servidor)

1. Actualizar `.env` con las credenciales Graph API descomentadas.
2. Ejecutar la app: `python app.py`
3. Ejecutar `flask test-email <tu-email>` (si se actualiza el comando CLI) o registrar un usuario y disparar un upload para que el flujo envíe un correo.
4. Verificar que el correo llega y que aparece en la carpeta "Enviados" de `tools-infinitecr@finplatechcr.com`.

### 6.2 Prueba de token (sin levantar Flask)

Se puede probar la adquisición del token y el envío con un script mínimo:

```python
# test_graph_send.py — solo para prueba, no parte del proyecto
import os
from dotenv import load_dotenv
load_dotenv()
from email_graph import send_email_graph

send_email_graph(
    to="evillarreal@infinite.com",   # tu correo
    subject="[ATM] Test Graph API",
    html_body="<p>Si recibes esto, Graph API funciona.</p>",
)
print("OK")
```

Ejecutar: `python test_graph_send.py`

Si falla, el error de MSAL será descriptivo (token inválido, permiso faltante, etc.).

### 6.3 Casos a verificar

- [ ] Envío básico (solo `to`, sin CC ni adjuntos)
- [ ] Envío con CC (registro de usuario envía copia a administrador)
- [ ] Envío con adjuntos (notificación de proceso completado con TXT/DOCX adjunto)
- [ ] Error de token (simular credenciales incorrectas — debe loggear error, no crashear Flask)
- [ ] Archivo adjunto grande > 20 MB (el límite ya existe en `app.py` línea 366 — debe enviar sin adjunto y con link de descarga)

---

## 7. Consideraciones de seguridad

- **No commitear `.env` con credenciales activas**. El `.gitignore` debe excluir `.env`. Verificar con `git check-ignore -v .env`.
- **El Client Secret tiene fecha de expiración**. Preguntarle a IT cuándo vence. Si vence, habrá que regenerarlo en Azure y actualizar el `.env` del servidor.
- **El secret actual es sensitivo** — con él + client_id + tenant_id, cualquiera puede enviar correos en nombre de `tools-infinitecr@finplatechcr.com`. Tratar como contraseña.
- **Application Access Policy** (descrita en sección 2.3) limita el radio de daño si las credenciales son comprometidas.

---

## 8. Orden de ejecución recomendado

```
[ ] Paso 0: Confirmar con IT que el App Registration tiene Mail.Send con admin consent
[ ] Paso 1: Probar credenciales con script mínimo (test_graph_send.py) — LOCAL
[ ] Paso 2: Actualizar .env (comentar Gmail, descomentar Graph API)
[ ] Paso 3: Descomentar import en app.py (línea 132)
[ ] Paso 4: Reemplazar cuerpo de send_email() en app.py
[ ] Paso 5: Prueba local completa (levantar app, disparar envío)
[ ] Paso 6: Subir cambios al servidor y repetir prueba
[ ] Paso 7: (Opcional) Eliminar configuración Flask-Mail del app.py
[ ] Paso 8: (Opcional) Agregar flask test-email-graph CLI
[ ] Paso 9: (Opcional) Pedir a IT que configure Application Access Policy
```

---

## 9. Rollback

Si algo falla en el servidor, para volver a Gmail SMTP:
1. En `.env` del servidor: comentar las líneas Graph API, descomentar Gmail.
2. En `app.py`: comentar el import de `email_graph`, restaurar el cuerpo original de `send_email()`.
3. Reiniciar Flask.

> Nota: Gmail SMTP tampoco funciona en el servidor corporativo (ese es el problema original). El rollback real sería a "sin envío de correo" hasta resolver la integración Graph API.

---

## Resumen ejecutivo

El archivo `email_graph.py` está **prácticamente listo** — implementa correctamente el flujo OAuth2 client credentials con MSAL y la Graph API. Los cambios reales al código son mínimos:

1. **Descomentar** el import en `app.py` (1 línea)
2. **Reemplazar** el cuerpo de `send_email()` en `app.py` (~15 líneas)
3. **Actualizar** el `.env` (comentar Gmail, descomentar Graph API)

El único bloqueante es confirmar con IT que el **permiso `Mail.Send` (Application) tiene Admin Consent** en el Azure App Registration.
