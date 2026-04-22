# Manual de Usuario — Audio-to-Minutes (ATM)

> **ATM** convierte archivos de audio, video o documentos de texto en transcripciones etiquetadas por hablante y, opcionalmente, genera minutas de reunión con inteligencia artificial. Todo el procesamiento ocurre en el servidor local — ningún archivo sale a la nube.

---

## Tabla de contenidos

1. [Acceso a la aplicación](#1-acceso-a-la-aplicación)
2. [Crear una cuenta](#2-crear-una-cuenta)
3. [Iniciar sesión](#3-iniciar-sesión)
4. [Recuperar contraseña](#4-recuperar-contraseña)
5. [Configurar Hugging Face](#5-configurar-hugging-face)
6. [Configurar Ollama](#6-configurar-ollama)
7. [Interfaz principal](#7-interfaz-principal)
8. [Subir y procesar un archivo](#8-subir-y-procesar-un-archivo)
9. [Configuración del procesamiento](#9-configuración-del-procesamiento)
10. [Monitoreo del proceso](#10-monitoreo-del-proceso)
11. [Descargar resultados](#11-descargar-resultados)
12. [Gestión de archivos](#12-gestión-de-archivos)
13. [Notificaciones por correo](#13-notificaciones-por-correo)
14. [Archivos generados](#14-archivos-generados)
15. [Preguntas frecuentes y solución de problemas](#15-preguntas-frecuentes-y-solución-de-problemas)

---

## 1. Acceso a la aplicación

Ingresar desde cualquier navegador a:

```
http://10.22.10.174:5001/
```

La aplicación es compatible con Google Chrome, Firefox, Microsoft Edge y Safari.

---

## 2. Crear una cuenta

Solo se pueden registrar correos con dominio **@infinite.com**. Si se intenta registrar otro dominio, el sistema rechazará el registro.

**Pasos:**

1. Ingresar a la URL de la aplicación. Si no tiene sesión activa, será redirigido a la página de registro/login.
2. Completar el formulario con:
   - **Correo electrónico** (debe ser `@infinite.com`)
   - **Contraseña**
   - **Confirmar contraseña** (debe coincidir exactamente)
3. Aceptar los términos y presionar **Crear Cuenta**.

![Página de registro](024.png)

4. Se enviará un correo de confirmación a la dirección ingresada. Se debe hacer clic en el enlace de activación que llegará al correo.

> ⚠️ El enlace de confirmación expira en **24 horas**. Si no se confirma en ese tiempo, se deberá solicitar uno nuevo.

5. Una vez confirmada la cuenta, ya es posible iniciar sesión.

---

## 3. Iniciar sesión

En la página de login ingresar:
- **Correo electrónico**
- **Contraseña**

Si las credenciales son incorrectas, aparecerá el mensaje *"Invalid email or password"*. Si la cuenta no ha sido confirmada por correo, aparecerá *"Please confirm your email first"*.

---

## 4. Recuperar contraseña

Si se olvida la contraseña:

1. En la página de login, hacer clic en **"Forgot password"**.
2. Ingresar el correo electrónico de la cuenta.
3. El sistema enviará un enlace de restablecimiento (independientemente de si el correo existe o no, por seguridad).
4. Hacer clic en el enlace del correo e ingresar la nueva contraseña dos veces.

> ⚠️ El enlace de restablecimiento expira en **30 minutos**.

---

## 5. Configurar Hugging Face

Hugging Face es la plataforma que aloja los modelos de diarización de hablantes (`pyannote/speaker-diarization-3.1` y `pyannote/segmentation-3.0`). Se necesita un token de acceso para que la aplicación pueda descargarlos y usarlos.

Este proceso se realiza **una sola vez** por usuario.

### 5.1 Crear una cuenta en Hugging Face

Ir a: [https://huggingface.co/join](https://huggingface.co/join)

![Página de inicio Hugging Face](001.png)

Completar el formulario, aceptar los términos y condiciones, y crear la cuenta.

![Completar el perfil](004.png)

Llegará un correo de confirmación. Hacer clic en el enlace para activar la cuenta.

![Correo de confirmación](005.png)

---

### 5.2 Aceptar el acceso al modelo `speaker-diarization-3.1`

Una vez dentro de Hugging Face, buscar `speaker-diarization-3.1` en el buscador.

![Búsqueda del modelo](006.png)

![Página del modelo](007.png)

El modelo requiere aceptar sus condiciones de uso. Hacer clic en **"Agree and access repository"**.

![Aceptar acceso al repositorio](008.png)

Completar el formulario con cualquier información requerida (nombre, organización, uso previsto) y confirmar.

![Completar formulario](009.png)

---

### 5.3 Aceptar el acceso al modelo `segmentation-3.0`

Repetir el mismo proceso para el modelo `segmentation-3.0`. Este es un modelo auxiliar que `speaker-diarization-3.1` usa internamente — **ambos deben estar aprobados**.

![Página segmentation-3.0](010.png)

Completar el formulario y aceptar el acceso.

![Aceptar segmentation-3.0](011.png)

---

### 5.4 Generar el token de acceso

Ir a: [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)

![Página de Access Tokens](013.png)

Hacer clic en **"New token"**.

![Crear nuevo token](015.png)

Asignar un nombre descriptivo al token (por ejemplo, `atm-app`) y seleccionar el tipo **read** — solo se necesita permisos de lectura.

Presionar **"Create token"**.

![Nombre y creación del token](016.png)

> ⚠️ **MUY IMPORTANTE:** El token solo se muestra **una sola vez**. Copiarlo y guardarlo en un lugar seguro antes de cerrar la ventana. Una vez cerrada, no hay forma de verlo nuevamente — solo se puede deshabilitar y crear uno nuevo.

---

### 5.5 Ingresar el token en la aplicación

En la interfaz principal de ATM, pegar el token en el campo **"Hugging Face Token"**.

![Campo Hugging Face Token](017.png)

El campo validará el token en tiempo real:
- ✅ Verde: formato válido (empieza con `hf_` y tiene al menos 20 caracteres)
- ❌ Rojo: formato inválido

El token queda guardado en la cuenta del usuario para sesiones futuras — no es necesario ingresarlo cada vez.

> Si el token es comprometido, deshabilitarlo en Hugging Face, crear uno nuevo, e ingresarlo nuevamente en la aplicación.

---

## 6. Configurar Ollama

Ollama es necesario **únicamente si se desea generar minutas con inteligencia artificial**. Si solo se necesita la transcripción, este paso puede omitirse.

### 6.1 Crear una cuenta en Ollama

Ingresar a: [https://ollama.com/](https://ollama.com/)

En el menú de hamburguesa (tres líneas en la parte superior derecha), seleccionar **Sign In** si ya se tiene cuenta, o **Sign Up** para crear una.

![Menú Ollama](018.png)

![Sign In Ollama](019.png)

![Sign Up Ollama](020.png)

---

### 6.2 Generar el API Key

Ir a: [https://ollama.com/settings/keys](https://ollama.com/settings/keys)

Hacer clic en **"New API Key"**, ingresar un nombre descriptivo y confirmar.

![Sección de API Keys](021.png)

![Crear API Key](022.png)

> ⚠️ Al igual que el token de Hugging Face, el API Key solo se muestra **una sola vez**. Copiarlo y guardarlo antes de cerrar la ventana.

![API Key generado](023.png)

---

### 6.3 Ingresar el API Key en la aplicación

En la interfaz principal, marcar la casilla **"Generate Minutes with AI"** para habilitar los campos de Ollama. Luego pegar el API Key en el campo **"Ollama Token"**.

El token queda guardado en la sesión del usuario para futuras consultas.

---

## 7. Interfaz principal

Una vez con sesión activa, la pantalla principal muestra las siguientes secciones:

| Sección | Descripción |
|---|---|
| **Upload File** | Zona de carga de archivos por arrastre o selección |
| **Configuration** | Parámetros del procesamiento (modelos, tokens, plantilla) |
| **Process file** | Botón para iniciar el proceso |
| **Execution Log** | Registro en tiempo real del proceso |
| **Download Results** | Archivos generados disponibles para descarga |
| **My Files** | Historial de archivos del usuario |

En la esquina superior derecha se muestra el correo del usuario activo y el botón de **Logout**. También hay un selector de idioma: 🇺🇸 Inglés / 🇪🇸 Español.

---

## 8. Subir y procesar un archivo

### 8.1 Tipos de archivos aceptados

| Tipo | Extensiones | Observación |
|---|---|---|
| **Video** | `.mp4`, `.avi`, `.mov`, `.mkv`, `.flv`, `.wmv`, `.webm` | Primero se extrae el audio |
| **Audio** | `.wav`, `.mp3`, `.ogg`, `.flac`, `.m4a` | Procesamiento más rápido que video |
| **Documentos** | `.docx`, `.md`, `.txt` | Saltan extracción y diarización |

**Tamaño máximo:** 5 GB por archivo.

### 8.2 Subir el archivo

Arrastrar el archivo directamente a la zona de carga, o hacer clic en ella para abrir el selector de archivos.

![Zona de carga de archivos](025.png)

Una vez seleccionado el archivo se mostrará su nombre. Para cambiarlo, hacer clic en el botón **×** y seleccionar otro.

### 8.3 Velocidad de procesamiento según tipo de archivo

La aplicación detecta automáticamente en qué etapa del flujo iniciar según el tipo de archivo:

```
Video  →  Extraer audio  →  Diarizar  →  Transcribir  →  [Minutas]
Audio  →                    Diarizar  →  Transcribir  →  [Minutas]
Documento →                                              Minutas (si aplica)
```

> Los videos tardan más porque incluyen extracción de audio. Los documentos son los más rápidos porque van directo a generación de minutas.

---

## 9. Configuración del procesamiento

### 9.1 Modelo de Whisper

Seleccionar el modelo de transcripción de voz a texto.

![Selector de modelo Whisper](026.png)

| Modelo | Velocidad | Precisión | Recomendado para |
|---|---|---|---|
| **tiny** | Muy rápido | Básica | Pruebas rápidas |
| **base** | Rápido | Buena | Uso general (por defecto) |
| **small** | Moderado | Mejor | Grabaciones claras |
| **medium** | Lento | Alta | Reuniones importantes |
| **large** | Muy lento | Máxima | Máxima precisión |

> Independientemente del modelo seleccionado, la calidad del audio original es el factor más determinante en el resultado. Un `base` con buena grabación puede superar a un `large` con audio deficiente.

---

### 9.2 Hugging Face Token

Campo obligatorio para archivos de audio y video. Ver [Sección 5](#5-configurar-hugging-face) para obtenerlo.

El indicador visual confirma si el token tiene formato válido:
- ✅ **Verde:** formato correcto
- ❌ **Rojo:** formato incorrecto (debe empezar con `hf_`)

---

### 9.3 Generar minutas con IA

Marcar la casilla **"Generate Minutes with AI"** para habilitar la generación automática de minutas. Al marcar esta casilla se habilitarán los campos:
- Ollama Token
- Modelo de IA
- Plantilla de minuta

Si no se marca, la aplicación solo produce la transcripción.

---

### 9.4 Modelo de IA para minutas

Con la casilla de minutas marcada, seleccionar el modelo de lenguaje:

![Selector de modelo de IA](028.png)

| Modelo | Tamaño | Características |
|---|---|---|
| **Qwen3-VL** | 235B | Por defecto; excelente balance calidad/velocidad |
| **GPT-OSS** | 120B | Alternativa rápida |
| **Llama 3.2** | 90B | Modelo open-source de Meta |
| **Mistral Large** | 123B | Alta capacidad en múltiples idiomas |

El modelo **Qwen3-VL 235B** es suficiente para la generación de minutas en la mayoría de los casos.

---

### 9.5 Plantilla de minuta

Con minutas habilitadas, se puede elegir entre una plantilla de la biblioteca o subir una propia.

#### Biblioteca de plantillas

![Biblioteca de plantillas](027.png)

| Plantilla | Ideal para |
|---|---|
| Free Format - General Meeting | Reuniones genéricas sin estructura definida |
| Free Format - Retrospective | Retrospectivas de equipo |
| Free Format - Vendor/Partner | Reuniones con proveedores o socios |
| Manager - One-on-One | Conversaciones 1:1 entre líder y colaborador |
| Manager - Team Sync | Sincronización de equipo con líder |
| Dev - Sprint Planning | Planificación de sprints ágiles |
| Dev - Technical Design | Revisiones de diseño técnico |
| BA - Requirements Gathering | Levantamiento de requerimientos |
| BA - Stakeholder Review | Revisiones con stakeholders |
| Data Eng - Pipeline Review | Revisiones de pipelines de datos |
| Data Viz - Dashboard Review | Revisiones de dashboards |
| DevOps - Change Deployment | Planificación de despliegues |
| DevOps - Incident Postmortem | Análisis post-incidente |

Al seleccionar una plantilla aparece el botón **"Show Preview"** para revisar su estructura antes de usarla.

#### Plantilla personalizada

Si ninguna plantilla de la biblioteca se ajusta, se puede subir un archivo `.txt` o `.md` propio en el campo **"Custom Minutes Template File"**.

> ⚠️ Una plantilla personalizada tiene **prioridad** sobre la selección de la biblioteca. Si se sube un archivo, se usará ese independientemente de lo que esté seleccionado en la lista.

---

### 9.6 Correos de notificación

La aplicación siempre envía notificaciones al correo del usuario activo. Adicionalmente, se pueden agregar más destinatarios:

1. Escribir el correo adicional en el campo **"Additional email"**.
2. Hacer clic en **"Add Email"**.
3. El correo aparece como una etiqueta removible junto al correo principal.
4. Para eliminarlo, hacer clic en la **×** de la etiqueta.

> ⚠️ Solo se pueden agregar correos con dominio **@infinite.com** como destinatarios adicionales. Esto es por confidencialidad — las transcripciones de reuniones pueden contener información sensible.

---

## 10. Monitoreo del proceso

### 10.1 Iniciar el proceso

Una vez configurado todo, hacer clic en **"Process file"**.

El botón se habilitará solo cuando:
- Hay un archivo seleccionado
- El token de Hugging Face tiene formato válido (para archivos de audio/video)

### 10.2 Cola de procesamiento

La aplicación puede procesar **hasta 2 trabajos simultáneamente**. Si ya hay 2 en curso al enviar un archivo, el trabajo entra a una cola FIFO y se indica la posición. Esta información también llega por correo.

### 10.3 Registro de ejecución en tiempo real

La sección **"Execution Log"** muestra el progreso en tiempo real con mensajes en formato:

```
[HH:MM:SS] Mensaje del proceso
```

Etapas típicas que aparecen en el log:

```
[10:05:01] Starting process...
[10:05:02] Starting speaker diarization...
[10:07:15] Diarization completed.
[10:07:16] Starting transcription...
[10:12:40] Transcription completed.
[10:12:41] Generating AI minutes...
[10:13:10] Minutes generation completed.
[10:13:11] Process completed. The code took 488.3 seconds to execute.
```

El log se actualiza automáticamente y se desplaza al mensaje más reciente.

---

## 11. Descargar resultados

Al finalizar el procesamiento, aparece la sección **"Download Results"** con los archivos generados disponibles para descarga.

> ⚠️ **IMPORTANTE:** Los archivos se eliminan automáticamente **6 horas después de ser generados** por gestión de almacenamiento. Descargar los archivos a tiempo o asegurarse de que llegarán por correo.

Hacer clic en el nombre de cada archivo para descargarlo.

---

## 12. Gestión de archivos

La sección **"My Files"** muestra todos los archivos del usuario activo, con:

- Nombre del archivo
- Tamaño
- Fecha de creación
- Botones de descarga y eliminación

Usar el botón **"Refresh List"** para actualizar la lista si los archivos no aparecen inmediatamente después del proceso.

---

## 13. Notificaciones por correo

La aplicación envía correos automáticos en tres momentos:

| Evento | Asunto | Contenido |
|---|---|---|
| **Inicio del proceso** | `Audio-to-Minutes: Processing started for {archivo}` | Confirmación de inicio y posición en cola |
| **Proceso exitoso** | `Audio-to-Minutes: {archivo} processed successfully` | Mensaje de éxito + archivos adjuntos (si son < 20 MB) |
| **Error en el proceso** | `Audio-to-Minutes: Processing failed for {archivo}` | Descripción del error |

Si los archivos de resultado superan los **20 MB**, el correo de éxito incluirá enlaces de descarga en lugar de adjuntos.

Los destinatarios son siempre el correo del usuario activo más cualquier correo adicional agregado antes de iniciar el proceso.

> Si se realizará la minuta de una reunión, se recomienda agregar en copia a los demás participantes. Así todos reciben los resultados sin necesidad de reenvíos, y se optimiza el uso del servidor al no procesar el mismo audio dos veces.

---

## 14. Archivos generados

Dependiendo del tipo de archivo enviado y las opciones seleccionadas, se generarán los siguientes archivos:

| Archivo | Formato | Descripción | Cuándo se genera |
|---|---|---|---|
| `*_resultado.mp3` | MP3 | Audio extraído del video | Solo para archivos de video |
| `*_resultado.wav` | WAV | Audio extraído del video | Solo para archivos de video |
| `*.csv` | CSV | Segmentos de diarización: inicio, fin, hablante | Audio y video |
| `*.txt` | TXT | Transcripción etiquetada por hablante | Audio y video |
| `*_minuta.txt` | Markdown | Minuta generada por IA | Si se marcó "Generate Minutes with AI" |
| `*_minuta_docx.docx` | DOCX | Minuta en formato Word | Si se marcó "Generate Minutes with AI" |

### Formato de la transcripción (.txt)

```
[00:00:05 --> 00:00:12] SPEAKER_00: Buenos días a todos, vamos a comenzar la reunión.
[00:00:13 --> 00:00:28] SPEAKER_01: Perfecto, los temas de hoy son el avance del proyecto...
[00:00:29 --> 00:00:45] SPEAKER_00: Exacto, empecemos con el estado del sprint...
```

---

## 15. Preguntas frecuentes y solución de problemas

### El token de Hugging Face aparece en rojo

- Verificar que el token empiece con `hf_`
- Debe tener al menos 20 caracteres
- No usar el token de ejemplo que aparece como placeholder
- Si el token fue copiado con espacios, borrar y pegar de nuevo

### El proceso falló — ¿qué hago?

1. Revisar el **Execution Log** para ver el mensaje de error específico
2. Verificar que el archivo no esté dañado o corrupto
3. Asegurarse de haber aceptado los dos modelos en Hugging Face: `speaker-diarization-3.1` y `segmentation-3.0`
4. Probar con un archivo más pequeño para descartar problemas de recursos
5. Si el error persiste, reenviar el archivo o contactar al administrador

### No llegó el correo de confirmación de cuenta

- Revisar la carpeta de spam o correo no deseado
- El enlace expira en 24 horas — si ya pasó ese tiempo, intentar registrarse nuevamente

### No recibo las notificaciones por correo

- Verificar que el correo de la cuenta esté correctamente escrito
- Revisar carpeta de spam
- El correo de notificaciones es `tools-infinitechcr@finplatechcr.com` — agregar a contactos de confianza

### Los archivos ya no están disponibles para descarga

Los archivos se eliminan automáticamente **6 horas después de ser generados**. Descargarlos antes o asegurarse de que estén adjuntos en el correo de notificación de finalización.

### ¿Puedo procesar varios archivos al mismo tiempo?

Sí. La aplicación acepta hasta **2 trabajos simultáneos** en total (entre todos los usuarios). Si ya hay 2 en curso, el trabajo entrará a la cola y comenzará automáticamente cuando haya capacidad disponible.

### La transcripción no separó bien los hablantes

La calidad de la diarización depende principalmente de:
- **Claridad del audio:** micrófonos cercanos al hablante dan mejores resultados
- **Superposición de voces:** si varias personas hablan al mismo tiempo, la separación es menos precisa
- **Número de hablantes:** a mayor cantidad de participantes, más difícil la separación

Para mejorar resultados, grabar en un ambiente con poco ruido de fondo y evitar que los participantes hablen simultáneamente.

### ¿Necesito ingresar mis tokens cada vez que entro?

No. Los tokens de Hugging Face y Ollama quedan guardados en la cuenta del usuario. Solo se deben ingresar nuevamente si se crean nuevos tokens (por ejemplo, por compromiso de seguridad).

---

*Manual generado para Audio-to-Minutes v1.0 — Infinite Computer Solutions*
