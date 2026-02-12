# Hugging Face & Ollama: Uso y Límites de Tokens

Este documento detalla la configuración, el propósito y las restricciones de los tokens de API necesarios para el funcionamiento de **Audio-to-Minutes**.

---

## 1. Hugging Face Token (`HF_TOKEN`)

### Propósito y Uso
*   **Diarización de Hablantes:** Se utiliza para autenticar la descarga y el uso de los modelos de `pyannote.audio`. Sin este token, la aplicación no podrá identificar quién habla en el audio.
*   **Repositorios Gated:** Debes aceptar el acceso manualmente en la web de Hugging Face para:
    1.  [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
    2.  [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)

### Límites y Restricciones
*   **Tipo de Token:** Debe ser un token de tipo **"Read"**.
*   **Cuotas:** Hugging Face no suele imponer límites de descarga para modelos públicos/gated tras la primera descarga (los modelos se guardan en el cache local del servidor/contenedor).
*   **Privacidad:** El token se guarda localmente en la base de datos de usuarios (`users.db`) y no se comparte externamente.

---

## 2. Ollama Token (`OLLAMA_API_KEY`)

### Propósito y Uso
*   **Generación de Minutas:** Se utiliza para enviar la transcripción final a un modelo de lenguaje (LLM) alojado y recibir un resumen estructurado en formato Markdown.
*   **Configuración:** En el código, el cliente apunta a `https://ollama.com` y requiere un token de portador (`Bearer`).

### Límites y Restricciones
*   **Velocidad de Generación:** Depende de la carga del servidor de Ollama y del tamaño del modelo seleccionado (ej. Qwen3 235B).
*   **Longitud del Contexto:** Transcripciones extremadamente largas (varias horas de audio) pueden exceder la ventana de contexto del modelo de IA, lo que podría resultar en resúmenes incompletos.

---

## 3. Límites Generales de la Aplicación

Para garantizar la estabilidad del servidor y el rendimiento óptimo, se han establecido los siguientes límites:

*   **Tamaño Máximo de Archivo:** **5 GB**. Cualquier archivo que exceda este tamaño será rechazado tanto por el cliente (JavaScript) como por el servidor (Flask).
*   **Formatos Soportados:** 
    *   Video: `.mp4, .avi, .mov, .mkv, .flv, .wmv, .webm`
    *   Audio: `.wav, .mp3, .ogg, .flac, .m4a`
*   **Persistencia de Archivos:** Todos los archivos cargados y generados (audio extraído, CSV, TXT, Minutas) se eliminan automáticamente **6 horas** después de su creación para liberar espacio en el servidor.
*   **Concurrencia:** La aplicación procesa **un solo archivo a la vez** por instancia para evitar la saturación de la memoria RAM y la GPU.

---

## 4. Requisitos de Hardware (Servidor)
*   **GPU:** Se recomienda una GPU NVIDIA con al menos 8GB de VRAM para procesar archivos de gran tamaño en tiempos razonables.
*   **RAM:** Mínimo 16GB recomendados para manejar el stream de archivos de hasta 5GB.