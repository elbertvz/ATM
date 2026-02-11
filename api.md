# API Reference - Audio To Minutes (ATM)

Base URL: `http://localhost:5000`

## Requisitos previos

1. Iniciar el servidor: `python app.py`
2. Registrarse en `/register` con un correo `@infinite.com`
3. Iniciar sesion en `/login`

> **Nota:** Todos los endpoints bajo `/api/` (excepto `/api/health`) requieren autenticacion.
> Si no estas logueado, el servidor responde con un redirect HTTP 302 a `/login`.

---

## Como probar las APIs

### Opcion 1: Navegador (DevTools Console)

1. Abre `http://localhost:5000` e inicia sesion
2. Presiona **F12** para abrir DevTools
3. Ve a la pestana **Console**
4. Copia y pega los comandos `fetch()` que se muestran en cada endpoint

### Opcion 2: Barra de direcciones del navegador

Solo funciona para endpoints **GET** que no requieran auth (como `/api/health`).
Para los demas, usa la Console del navegador porque ya tienes la cookie de sesion activa.

---

## Endpoints

### 1. GET /api/health

**Descripcion:** Verifica que las dependencias criticas del sistema esten funcionando.

**Autenticacion:** No requiere login.

**Probar en navegador:** Ir directamente a `http://localhost:5000/api/health`

**Probar en Console:**

```javascript
fetch('/api/health').then(r => r.json()).then(console.log)
```

**Respuesta exitosa (HTTP 200):**

```json
{
    "status": "ok",
    "services": {
        "database": true,
        "uploads_folder": true,
        "ffmpeg": true
    }
}
```

**Respuesta con fallo (HTTP 503):**

```json
{
    "status": "critical",
    "services": {
        "database": true,
        "uploads_folder": true,
        "ffmpeg": false
    }
}
```

**Que verificar:**

- [ ] Devuelve HTTP 200 cuando todo esta bien
- [ ] Devuelve HTTP 503 si alguna dependencia falla
- [ ] El campo `status` es `"ok"` o `"critical"`
- [ ] Los tres servicios (`database`, `uploads_folder`, `ffmpeg`) estan presentes
- [ ] Funciona SIN iniciar sesion

---

### 2. GET /api/status

**Descripcion:** Devuelve el estado del servidor, tiempo de actividad y si hay un procesamiento en curso.

**Autenticacion:** Requiere login.

**Probar en Console:**

```javascript
fetch('/api/status').then(r => r.json()).then(console.log)
```

**Respuesta esperada (HTTP 200):**

```json
{
    "status": "online",
    "server_time": "2026-02-11T11:33:44.584442",
    "uptime_since": "2026-02-11 11:25:28",
    "processing": false
}
```

**Que verificar:**

- [ ] `status` es `"online"`
- [ ] `server_time` tiene formato ISO 8601 (YYYY-MM-DDTHH:MM:SS)
- [ ] `uptime_since` tiene formato legible (YYYY-MM-DD HH:MM:SS)
- [ ] `processing` es `false` cuando no hay archivos procesandose
- [ ] `processing` es `true` mientras se procesa un archivo (probar subiendo un archivo y consultando inmediatamente)

---

### 3. GET /api/config

**Descripcion:** Devuelve la configuracion disponible de la aplicacion (modelos, formatos, limites).

**Autenticacion:** Requiere login.

**Probar en Console:**

```javascript
fetch('/api/config').then(r => r.json()).then(console.log)
```

**Respuesta esperada (HTTP 200):**

```json
{
    "success": true,
    "data": {
        "whisper_models": ["tiny", "base", "small", "medium", "large"],
        "ollama_models": ["qwen3-vl:235b", "gpt-oss:120b", "llama3.2:90b", "mistral-large:123b"],
        "supported_formats": ["mp4", "avi", "mov", "mkv", "flv", "wmv", "webm", "wav", "mp3", "ogg", "flac", "m4a"],
        "max_file_size_gb": 5
    }
}
```

**Que verificar:**

- [ ] `success` es `true`
- [ ] `whisper_models` contiene 5 modelos
- [ ] `ollama_models` contiene 4 modelos
- [ ] `supported_formats` contiene 12 formatos
- [ ] `max_file_size_gb` es `5`

---

### 4. POST /api/validate-token

**Descripcion:** Valida el formato de un token de Hugging Face u Ollama (validacion local, no llama a APIs externas).

**Autenticacion:** Requiere login.

**Probar en Console (token HF valido):**

```javascript
fetch('/api/validate-token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'hf', value: 'hf_abcdefghijklmnopqrstuvwxyz' })
}).then(r => r.json()).then(console.log)
```

**Respuesta esperada:**

```json
{
    "valid": true,
    "message": "Valid token"
}
```

**Probar en Console (token HF invalido):**

```javascript
fetch('/api/validate-token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'hf', value: 'token_sin_prefijo' })
}).then(r => r.json()).then(console.log)
```

**Respuesta esperada:**

```json
{
    "valid": false,
    "message": "HF token must start with 'hf_'"
}
```

**Probar en Console (token Ollama valido):**

```javascript
fetch('/api/validate-token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'ollama', value: 'mi_token_ollama_valido' })
}).then(r => r.json()).then(console.log)
```

**Que verificar:**

- [ ] Token HF valido: empieza con `hf_`, longitud >= 20 caracteres -> `valid: true`
- [ ] Token HF sin prefijo `hf_` -> `valid: false`
- [ ] Token HF muy corto (< 20 chars) -> `valid: false`
- [ ] Token HF vacio -> `valid: false`
- [ ] Token HF placeholder `"insert_token_here"` -> `valid: false`
- [ ] Token Ollama valido: longitud >= 10 -> `valid: true`
- [ ] Token Ollama muy corto (< 10 chars) -> `valid: false`
- [ ] Type desconocido (ej: `"unknown"`) -> `valid: false`

---

### 5. GET /api/user/tokens

**Descripcion:** Devuelve los tokens almacenados del usuario actual, enmascarados por seguridad.

**Autenticacion:** Requiere login.

**Probar en Console:**

```javascript
fetch('/api/user/tokens').then(r => r.json()).then(console.log)
```

**Respuesta esperada (con tokens guardados):**

```json
{
    "success": true,
    "data": {
        "hf_token": "hf_abc...xyz",
        "ollama_token": "mi_tok...ido",
        "hf_token_set": true,
        "ollama_token_set": true
    }
}
```

**Respuesta esperada (sin tokens guardados):**

```json
{
    "success": true,
    "data": {
        "hf_token": "",
        "ollama_token": "",
        "hf_token_set": false,
        "ollama_token_set": false
    }
}
```

**Que verificar:**

- [ ] Los tokens estan enmascarados (primeros 6 caracteres + `...` + ultimos 3)
- [ ] `hf_token_set` refleja si el usuario tiene un token HF guardado
- [ ] `ollama_token_set` refleja si el usuario tiene un token Ollama guardado
- [ ] Nunca muestra el token completo

---

### 6. PUT /api/user/tokens

**Descripcion:** Actualiza los tokens del usuario actual.

**Autenticacion:** Requiere login.

**Probar en Console (actualizar token HF):**

```javascript
fetch('/api/user/tokens', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ hf_token: 'hf_nuevo_token_de_prueba_12345' })
}).then(r => r.json()).then(console.log)
```

**Respuesta esperada (HTTP 200):**

```json
{
    "success": true,
    "message": "Tokens updated"
}
```

**Probar en Console (sin body):**

```javascript
fetch('/api/user/tokens', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' }
}).then(r => r.json()).then(console.log)
```

**Respuesta esperada (HTTP 400):**

```json
{
    "success": false,
    "error": {
        "code": "ERR_NO_DATA",
        "message": "No data provided"
    }
}
```

**Que verificar:**

- [ ] Se puede actualizar solo `hf_token`
- [ ] Se puede actualizar solo `ollama_token`
- [ ] Se pueden actualizar ambos a la vez
- [ ] Despues de actualizar, `/api/user/tokens` (GET) refleja el cambio
- [ ] Sin body devuelve error 400

---

### 7. POST /api/upload

**Descripcion:** Sube un archivo de audio/video e inicia el procesamiento en segundo plano.

**Autenticacion:** Requiere login.

**Probar en Console (solo para ver el error sin archivo):**

```javascript
fetch('/api/upload', {
    method: 'POST',
    body: new FormData()
}).then(r => r.json()).then(console.log)
```

**Respuesta esperada (HTTP 400):**

```json
{
    "success": false,
    "error": "No file provided"
}
```

**Probar subida completa (desde la UI):**

1. Seleccionar un archivo .mp4 o .wav en la interfaz
2. Ingresar un token HF valido
3. Hacer clic en "Process File"
4. Verificar que el Execution Log muestra mensajes en tiempo real

**Codigos de error:**

| Codigo HTTP | Condicion |
|-------------|-----------|
| 400 | No se envio archivo |
| 400 | Nombre de archivo vacio |
| 400 | Formato no soportado |
| 400 | Token HF invalido |
| 409 | Ya hay un archivo procesandose |
| 500 | Error al guardar archivo |

**Que verificar:**

- [ ] Archivo valido (.mp4, .wav, etc.) con token HF valido -> `success: true`
- [ ] Sin archivo -> error 400
- [ ] Formato invalido (.pdf, .txt, etc.) -> error 400
- [ ] Token HF invalido -> error 400
- [ ] Subir segundo archivo mientras se procesa el primero -> error 409
- [ ] El procesamiento aparece en los logs en tiempo real

---

### 8. GET /api/logs

**Descripcion:** Stream de logs en tiempo real usando Server-Sent Events (SSE). Se usa automaticamente por el frontend durante el procesamiento.

**Autenticacion:** Requiere login.

**Probar en Console:**

```javascript
const es = new EventSource('/api/logs');
es.onmessage = (e) => console.log(JSON.parse(e.data));
// Para cerrar: es.close()
```

**Tipos de eventos:**

```json
{"type": "log", "message": "[11:30:00] Starting process..."}
{"type": "complete"}
{"type": "error"}
{"type": "keepalive"}
```

**Que verificar:**

- [ ] Recibe mensajes tipo `log` durante el procesamiento
- [ ] Recibe `complete` cuando el procesamiento termina exitosamente
- [ ] Recibe `error` si el procesamiento falla
- [ ] Recibe `keepalive` si no hay mensajes por 30 segundos

---

### 9. GET /api/results

**Descripcion:** Devuelve los archivos generados por el ultimo procesamiento completado.

**Autenticacion:** Requiere login.

**Probar en Console:**

```javascript
fetch('/api/results').then(r => r.json()).then(console.log)
```

**Respuesta esperada (con resultados):**

```json
{
    "success": true,
    "files": [
        {"name": "20260211_113000_video_resultado.mp3", "type": "MP3 Audio", "url": "/api/download/20260211_113000_video_resultado.mp3"},
        {"name": "20260211_113000_video_resultado.wav", "type": "WAV Audio", "url": "/api/download/20260211_113000_video_resultado.wav"},
        {"name": "20260211_113000_video_resultado.csv", "type": "Diarization CSV", "url": "/api/download/20260211_113000_video_resultado.csv"},
        {"name": "20260211_113000_video_resultado.txt", "type": "Transcription TXT", "url": "/api/download/20260211_113000_video_resultado.txt"},
        {"name": "20260211_113000_video_resultado_minuta.txt", "type": "AI Minutes", "url": "/api/download/20260211_113000_video_resultado_minuta.txt"}
    ]
}
```

**Respuesta esperada (sin resultados):**

```json
{
    "success": false,
    "error": "No results available"
}
```

**Que verificar:**

- [ ] Sin procesamiento previo -> `success: false`
- [ ] Despues de procesamiento exitoso -> lista de archivos con URLs de descarga
- [ ] Cada archivo tiene `name`, `type` y `url`
- [ ] Las URLs de descarga apuntan a `/api/download/...`

---

### 10. GET /api/download/{filename}

**Descripcion:** Descarga un archivo de resultado especifico.

**Autenticacion:** Requiere login.

**Probar en Console:**

```javascript
// Primero obtener la lista de archivos
fetch('/api/results').then(r => r.json()).then(data => {
    if (data.success && data.files.length > 0) {
        // Abrir el primer archivo en nueva pestana
        window.open(data.files[0].url, '_blank');
    }
})
```

**Probar archivo inexistente:**

```javascript
fetch('/api/download/archivo_que_no_existe.txt').then(r => r.json()).then(console.log)
```

**Respuesta esperada (HTTP 404):**

```json
{
    "error": "File not found"
}
```

**Que verificar:**

- [ ] Archivo existente -> descarga el archivo (HTTP 200)
- [ ] Archivo inexistente -> error 404
- [ ] El archivo se descarga como attachment (el navegador ofrece guardar)

---

### 11. DELETE /api/files/{filename}

**Descripcion:** Elimina un archivo especifico de la carpeta de resultados.

**Autenticacion:** Requiere login.

**Probar en Console:**

```javascript
// Primero ver que archivos hay
fetch('/api/results').then(r => r.json()).then(data => {
    console.log('Archivos disponibles:', data.files);
})

// Luego eliminar uno (reemplazar el nombre del archivo)
fetch('/api/files/nombre_del_archivo.txt', {
    method: 'DELETE'
}).then(r => r.json()).then(console.log)
```

**Respuesta exitosa (HTTP 200):**

```json
{
    "success": true,
    "message": "File nombre_del_archivo.txt deleted"
}
```

**Respuesta archivo no encontrado (HTTP 404):**

```json
{
    "success": false,
    "error": {
        "code": "ERR_FILE_NOT_FOUND",
        "message": "File not found"
    }
}
```

**Que verificar:**

- [ ] Eliminar archivo existente -> `success: true`
- [ ] Eliminar archivo inexistente -> error 404
- [ ] Despues de eliminar, el archivo ya no aparece en `/api/results`
- [ ] Despues de eliminar, `/api/download/{filename}` devuelve 404

---

### 12. GET /api/history

**Descripcion:** Devuelve el historial de todos los procesamientos realizados por el usuario actual.

**Autenticacion:** Requiere login.

**Probar en Console:**

```javascript
fetch('/api/history').then(r => r.json()).then(console.log)
```

**Respuesta esperada (con historial):**

```json
{
    "success": true,
    "data": [
        {
            "id": 1,
            "original_filename": "reunion_equipo.mp4",
            "status": "completed",
            "whisper_model": "base",
            "created_at": "2026-02-11T11:30:00",
            "completed_at": "2026-02-11T11:35:00",
            "result_files": ["resultado.mp3", "resultado.wav", "resultado.csv", "resultado.txt"],
            "error_message": null
        }
    ]
}
```

**Respuesta esperada (sin historial):**

```json
{
    "success": true,
    "data": []
}
```

**Que verificar:**

- [ ] Sin procesamientos previos -> `data` es una lista vacia `[]`
- [ ] Despues de procesar un archivo -> aparece en el historial con status `"completed"`
- [ ] Si un procesamiento falla -> aparece con status `"failed"` y `error_message`
- [ ] El historial esta ordenado de mas reciente a mas antiguo
- [ ] Cada usuario solo ve SU historial (no el de otros usuarios)
- [ ] `result_files` contiene la lista de nombres de archivos generados

---

## Resumen de endpoints

| # | Metodo | Endpoint | Auth | Descripcion |
|---|--------|----------|------|-------------|
| 1 | GET | `/api/health` | No | Health check de dependencias |
| 2 | GET | `/api/status` | Si | Estado del servidor y procesamiento |
| 3 | GET | `/api/config` | Si | Configuracion disponible |
| 4 | POST | `/api/validate-token` | Si | Validar formato de token |
| 5 | GET | `/api/user/tokens` | Si | Tokens del usuario (enmascarados) |
| 6 | PUT | `/api/user/tokens` | Si | Actualizar tokens del usuario |
| 7 | POST | `/api/upload` | Si | Subir archivo e iniciar procesamiento |
| 8 | GET | `/api/logs` | Si | Stream SSE de logs en tiempo real |
| 9 | GET | `/api/results` | Si | Archivos del ultimo procesamiento |
| 10 | GET | `/api/download/{filename}` | Si | Descargar archivo de resultado |
| 11 | DELETE | `/api/files/{filename}` | Si | Eliminar archivo de resultado |
| 12 | GET | `/api/history` | Si | Historial de procesamientos |

## Codigos HTTP comunes

| Codigo | Significado |
|--------|-------------|
| 200 | Exito |
| 302 | Redirect a login (no autenticado) |
| 400 | Error de validacion (datos faltantes o invalidos) |
| 404 | Recurso no encontrado |
| 409 | Conflicto (ya hay un procesamiento en curso) |
| 500 | Error interno del servidor |
| 503 | Servicio no disponible (health check fallo) |

## Flujo completo de prueba (end-to-end)

1. **Verificar salud:** `GET /api/health` -> todo en `true`
2. **Registrarse:** Ir a `/register` con correo `@infinite.com`
3. **Iniciar sesion:** Ir a `/login`
4. **Verificar config:** `GET /api/config` -> ver modelos y formatos
5. **Ver tokens:** `GET /api/user/tokens` -> verificar si hay tokens guardados
6. **Actualizar token HF:** `PUT /api/user/tokens` con un token valido
7. **Verificar status:** `GET /api/status` -> `processing: false`
8. **Subir archivo:** Desde la UI, subir un .mp4 con token HF valido
9. **Ver logs:** Los logs aparecen en tiempo real en la UI (via `/api/logs` SSE)
10. **Verificar status durante procesamiento:** `GET /api/status` -> `processing: true`
11. **Ver resultados:** `GET /api/results` -> lista de archivos generados
12. **Descargar archivo:** Clic en los botones de descarga o `GET /api/download/{filename}`
13. **Ver historial:** `GET /api/history` -> el procesamiento aparece como `"completed"`
14. **Eliminar archivo:** `DELETE /api/files/{filename}` -> `success: true`
15. **Verificar eliminacion:** `GET /api/download/{filename}` -> error 404

## Notas importantes

- Los archivos generados se eliminan automaticamente **6 horas** despues del procesamiento
- Solo se puede procesar **1 archivo a la vez** (restriccion MVP)
- Los tokens se guardan en la base de datos SQLite por usuario
- El tamano maximo de archivo es **5 GB**
- Formatos soportados: MP4, AVI, MOV, MKV, FLV, WMV, WEBM, WAV, MP3, OGG, FLAC, M4A
