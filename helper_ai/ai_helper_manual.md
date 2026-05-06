# Claude Code via Proxy SSH
**Manual de uso — Evillarreal / Fiserv**

---

## Cómo funciona

Acceso a ai en la red, si hay problemas. La solución usa tres capas:

1. **Túnel SSH** (puerto 1080) — sale por el servidor Ubuntu `da-dev@10.22.10.174`
2. **Puente HTTP→SOCKS5** (puerto 8080) — convierte el proxy HTTP que entiende Node.js a SOCKS5
3. **Claude Code / VSCode / otras herramientas** — apuntan al puente vía variables de entorno `HTTP_PROXY` / `HTTPS_PROXY`

---

## Prerequisitos (solo una vez)

**Instalar el puente:**
```cmd
npm install -g http-proxy-to-socks
```

**Tener los archivos .bat en una carpeta accesible, por ejemplo:**
```
C:\Users\evillarreal\scripts\ai_help.bat
C:\Users\evillarreal\scripts\ai_proxy.bat
```

---

## Uso diario

### Paso 1 — Levantar el túnel SSH
Abrir una ventana de CMD y dejarla corriendo todo el día:
```cmd
ssh -D 1080 da-dev@10.22.10.174
```
> ⚠ Esta ventana no se cierra. Si la cerrás, se cae el proxy y todo lo que depende de él.

### Paso 2 — Ejecutar claude_proxy.bat
En una nueva ventana de CMD. Este bat:
- Verifica que el túnel SSH esté activo (si no, avisa con instrucciones)
- Levanta el puente hpts en segundo plano (puerto 8080)
- Configura las variables de proxy en esa ventana
- Lanza Claude Code

### Paso 3 — Cada ventana CMD adicional
Para cualquier otra ventana que necesite proxy, correr `ai_proxy.bat` antes de trabajar:
```cmd
ai_proxy.bat
```
Luego ya se puede correr cualquier cosa con proxy activo:
```cmd
code .
claude
```
> ℹ Buena práctica: activar el proxy en toda ventana nueva aunque algunas herramientas funcionen sin él.

---

## Extensiones en VSCode

| Extensión | Necesita proxy | Motivo |
|---|---|---|
| Claude | No | Usa OAuth, dominio no bloqueado |
| Gemini Code Assist | No | Mismo caso que Claude |
| Codex (OpenAI) | Sí | Llama a `api.openai.com`, bloqueado |

> ℹ Recomendado: siempre lanzar VSCode desde un CMD con `ai_proxy.bat` ejecutado, así todas las extensiones funcionan sin excepción.

---

## Diagnóstico rápido

**Verificar que el túnel está activo:**
```cmd
netstat -an | findstr "1080"
```
Debe aparecer una línea con `LISTENING` en `127.0.0.1:1080`.

**Claude Code se queda esperando sin responder:**
- Verificar que la ventana SSH esté abierta
- Verificar que hpts esté corriendo (ventana minimizada "hpts-bridge")
- Cerrar Claude, re-ejecutar `ai_help.bat`

**Errores ECONNRESET en la ventana hpts:**
Son normales. Son conexiones que Claude Code intenta a dominios bloqueados (telemetría, actualizaciones). No afectan el funcionamiento.

---

## Notas

- Chrome sigue usando su propio proxy: `--proxy-server="socks5://127.0.0.1:1080"`
- Ambos (Chrome y las herramientas CLI) dependen del mismo túnel SSH en el puerto 1080
- El puente hpts se levanta automáticamente con `ai_hepl.bat`, no hace falta correrlo aparte
- Al reiniciar la PC hay que repetir desde el Paso 1
- Las variables `set` son locales a cada ventana CMD — no se propagan automáticamente a otras ventanas
