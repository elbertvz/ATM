# Audio-to-Minutes - Developer Guide

## Project Overview

**Audio-to-Minutes** is a local-first, AI-powered application designed to transform audio and video recordings into structured, speaker-identified transcripts and summarized meeting minutes.

It leverages state-of-the-art open-source models:
*   **Transcription:** OpenAI Whisper
*   **Speaker Diarization:** PyAnnote Audio
*   **Summarization:** Ollama (Local LLMs)

The project offers multiple interfaces:
1.  **Web Interface (Flask):** The primary modern interface, designed for local or server deployment.
2.  **CLI (Command Line):** For batch processing and automation.
3.  **Desktop GUI (Tkinter):** A legacy/alternative local interface.

## Architecture

The system follows a layered architecture to separate concerns between the user interface and the heavy media processing logic.

### 1. Presentation Layer
*   **Web (`app.py`):** A Flask application that handles file uploads, SSE (Server-Sent Events) for real-time logs, and serving results. It uses `threading` to run processing in the background without blocking the server.
*   **GUI (`atm_gui.py`):** A Tkinter-based desktop wrapper.
*   **CLI (`AudioTranscript.py`):** The `main()` function handles argument parsing for terminal usage.

### 2. Adapter Layer
*   **`flask_processor.py`:** Contains `FlaskAudioProcessor`. This class adapts the core `AudioTranscriber` for the web context. It intercepts log messages to feed the SSE stream (`log_queue`) and disables CLI-specific features like `tqdm` progress bars.

### 3. Service Layer
*   **`AudioTranscript.py`:** Contains the `AudioTranscriber` class. This is the main entry point for the business logic. It orchestrates the pipeline:
    1.  `extract_audio()`: Video -> Audio (WAV/MP3).
    2.  `diarize()`: Audio -> Speaker Segments (CSV).
    3.  `transcribe()`: Audio + Segments -> Final Text (TXT).

### 4. Domain/Core Layer
*   **`Audio_To_Minutes.py`:** The foundational module containing the low-level implementations of audio processing functions, FFmpeg wrappers, and timeline logic.

## Getting Started

### Prerequisites
*   **Python:** 3.10 or higher.
*   **FFmpeg:** Must be installed system-wide or placed in `codecs/`. The app attempts to detect it automatically.
*   **Hardware:** 8GB+ RAM recommended. NVIDIA GPU with CUDA 11.8+ is highly recommended for reasonable processing times.

### Installation

1.  **Clone the repository:**
    ```bash
    git clone <repo_url>
    cd ATM
    ```

2.  **Create a virtual environment:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # Linux/Mac
    # or
    venv\Scripts\activate     # Windows
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Environment Configuration:**
    Create a `.env` file in the root directory:
    ```env
    HUGGINGFACE_TOKEN=hf_your_token_here  # Required for PyAnnote
    OLLAMA_API_KEY=your_ollama_key        # Optional, for summaries
    ```

## Running the Application

### Web Interface (Recommended)
Starts the Flask server. By default, it opens `http://localhost:5000`.

```bash
python app.py
```

### Command Line Interface (CLI)
Process a specific file directly from the terminal.

```bash
# Process a video file
python AudioTranscript.py path/to/video.mp4

# Specify a Whisper model (tiny, base, small, medium, large)
python AudioTranscript.py meeting.wav --whisper-model medium
```

### Desktop GUI
Starts the Tkinter interface.

```bash
python atm_gui.py
```

## Project Structure

```text
/
├── app.py                  # Main Flask Web Server
├── flask_processor.py      # Flask Adapter for audio processing
├── AudioTranscript.py      # Main Service Class (AudioTranscriber)
├── Audio_To_Minutes.py     # Core Domain Logic & Utils
├── atm_gui.py              # Desktop GUI (Tkinter)
├── requirements.txt        # Python Dependencies
├── PLAN_MIGRACION.md       # Roadmap for cloud deployment
├── README.md               # General user documentation
├── templates/              # HTML Templates (Flask)
│   └── index.html
├── static/                 # Static Assets (CSS, JS)
├── tests/                  # Unit and Integration Tests
└── uploads/                # Temporary storage for uploads & results
```

## Development & Testing

### AI Developer Workflow
Whenever the AI agent makes a change to the codebase, it must strictly follow this procedure:
1.  **Stage changes:** `git add .`
2.  **Commit changes:** `git commit -m "GEMINI: {comment} yyyy_mm_dd_hh_mm"`
3.  **Local Only:** NEVER perform `git push`, `git pull`, or `git fetch`. All work remains on the local machine.
4.  **Privacy:** This workflow is a private agreement for internal tracking.

### Testing
The project uses `pytest`. Tests are located in the `tests/` directory.

```bash
# Run all tests
pytest

# Run tests with coverage
pytest --cov=.
```

**Note:** Some tests usually mock heavy dependencies (like Whisper or PyAnnote) to run quickly.

### Code Style
*   **Docstrings:** The codebase uses detailed docstrings (NumPy/SciPy style) for modules and functions. Maintain this standard for new code.
*   **Type Hinting:** Use Python type hints (`typing` module) for function arguments and return values.
*   **Logging:** Use the callback-based logging pattern seen in `_log` functions to ensure compatibility with both CLI (print) and Web/GUI (queues/widgets).

### Migration Plan
The project is currently in a transition phase to become a fully hosted web service. Refer to `PLAN_MIGRACION.md` for details on the server requirements, deployment strategy (DigitalOcean/Azure), and roadmap.
