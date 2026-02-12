# Hugging Face Gated Repositories

Para que la aplicación **Audio-to-Minutes** funcione correctamente, debes aceptar los términos y condiciones de los siguientes repositorios en Hugging Face utilizando tu cuenta:

### 1. Motor de Diarización Principal
*   **Repositorio:** [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
*   **Razón:** Es el modelo invocado directamente en `Audio_To_Minutes.py` y `AudioTranscript.py`.

### 2. Modelo de Segmentación (Dependencia)
*   **Repositorio:** [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
*   **Razón:** El modelo 3.1 utiliza este repositorio internamente para la segmentación de audio. Sin este acceso, la descarga fallará.

---

## Instrucciones de Configuración
1.  Inicia sesión en [Hugging Face](https://huggingface.co/).
2.  Visita cada uno de los enlaces anteriores.
3.  Haz clic en el botón **"Agree and access repository"** (Aceptar y acceder al repositorio).
4.  Genera un **User Access Token** (tipo "Read") en tu [Configuración de Perfil](https://huggingface.co/settings/tokens).
5.  Copia ese token en el campo correspondiente de la interfaz web o en tu archivo `.env`.

> **Nota:** Los modelos de **OpenAI Whisper** (tiny, base, small, medium, large) utilizados para la transcripción son de acceso público y no requieren este proceso.
