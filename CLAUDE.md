# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Audio-to-Minutes (ATM) is a locally-run application that converts audio/video files into speaker-labeled transcriptions and optionally generates AI meeting minutes. It uses PyAnnote for speaker diarization, OpenAI Whisper for speech-to-text, and Ollama for AI minutes generation. Everything runs locally — no cloud processing.

## Commands

```bash
# Run the Flask web server (opens browser at http://localhost:5000)
python app.py

# Run the Tkinter GUI
python atm_gui.py

# CLI usage
python Audio_To_Minutes.py video.mp4 --whisper-model base --token hf_xxx
python AudioTranscript.py video.mp4 --whisper-model medium

# Run all tests
pytest tests/

# Run tests with coverage
pytest tests/ --cov=. --cov-report=html

# Run a single test file
pytest tests/test_app.py -v

# Activate the virtual environment
source .vatm/bin/activate
```

## Architecture

The system has a layered architecture with two presentation frontends sharing a common processing backend:

```
Presentation Layer          Adapter Layer           Core Engine
─────────────────          ─────────────          ─────────────
app.py (Flask web)  ──→  flask_processor.py  ──→  AudioTranscript.py  ──→  Audio_To_Minutes.py
atm_gui.py (Tkinter) ──────────────────────────→  AudioTranscript.py  ──→  Audio_To_Minutes.py
```

**Audio_To_Minutes.py** — Core pipeline with all processing functions: audio extraction (MoviePy/FFmpeg), speaker diarization (PyAnnote), transcription (Whisper), SRT parsing, and text cleanup. Heavy dependencies are lazily imported. Also has a CLI entry point via `cli_main()`. Must call `setup_ffmpeg_path()` before MoviePy imports.

**AudioTranscript.py** — OOP wrapper (`AudioTranscriber` class) around Audio_To_Minutes functions. Provides `process_video()`, `process_audio()`, `extract_audio()`, `diarize()`, and `transcribe()` methods. Supports toggling progress bars and callback-based logging for GUI/web integration.

**flask_processor.py** — `FlaskAudioProcessor` adapter that wraps `AudioTranscriber` with progress bars disabled and timestamped log messages routed through a callback (used for SSE streaming).

**app.py** — Flask server with REST endpoints (`/upload`, `/validate-token`, `/download/<filename>`, `/results`, `/status`) and SSE log streaming (`/logs`). Only one processing job at a time (global `processing_lock`). Background processing runs in daemon threads.

**atm_gui.py** — Tkinter GUI with token management (`load_token_from_env`, `save_tokens_to_env`), Ollama minutes generation (`generate_minutes_with_ollama`), and `build_gui()` entry point. Note: `app.py` imports token functions from this module.

## Processing Pipeline

1. **Extract audio** (video only): Video → MP3 + WAV via MoviePy/FFmpeg
2. **Diarize**: WAV → CSV (start, end, speaker) via PyAnnote `speaker-diarization-3.1`
3. **Transcribe**: WAV + CSV → TXT with speaker-labeled timestamps via Whisper
4. **Minutes** (optional): TXT → Markdown minutes via Ollama streaming API

Output files are saved alongside the input file with suffixes: `_resultado.mp3`, `_resultado.wav`, `.csv`, `.txt`, `_minuta.txt`.

## Key Patterns

- **Lazy imports**: Heavy ML libraries (torch, whisper, pyannote, moviepy, pandas) are imported inside functions, not at module level. This keeps startup fast and allows the modules to be imported without GPU/ML dependencies installed.
- **Silent variants**: Processing functions have `_silent` counterparts (e.g., `_diarize_audio_file_silent`) that suppress output, designed to run inside `duration_bar_with_process()` in background threads.
- **Logging callback**: Most functions accept an optional `logger_callback` parameter. Pass `None` for console output, or a callable for GUI/web logging.
- **Token management**: HF token stored as `HUGGINGFACE_TOKEN`, Ollama token as `OLLAMA_API_KEY` in `.env`. Tokens are validated syntactically (not against APIs).

## Testing

Tests use pytest with heavy mocking of ML dependencies (Whisper, PyAnnote, MoviePy). Shared fixtures are in `tests/conftest.py`. Custom markers: `@pytest.mark.slow`, `@pytest.mark.integration`, `@pytest.mark.requires_gpu`.

## Git Workflow (OBLIGATORIO)

Después de CUALQUIER cambio en el proyecto, sin excepción, ejecutar:

```bash
git add .
git commit -m "CLAUDE: {descripcion del cambio} YYYY_MM_DD_HH_MM"
```

Reglas estrictas:
- **NUNCA** hacer `git push`, `git pull`, ni `git fetch`. Todo el trabajo es LOCAL.
- **NUNCA** aparecer como co-autor. No agregar `Co-Authored-By` en los commits.
- El formato del mensaje es exactamente: `CLAUDE: {comentario} YYYY_MM_DD_HH_MM` con la fecha/hora actual.
- Esto aplica a cada cambio, por pequeño que sea.

## Requirements

- Python 3.10+
- FFmpeg must be available either in `codecs/ffmpeg-master/ffmpeg/bin/` or system PATH
- Hugging Face token required for diarization (must accept PyAnnote model license)
- CUDA GPU optional but significantly speeds up Whisper and PyAnnote
- Ollama token only needed if generating AI minutes
