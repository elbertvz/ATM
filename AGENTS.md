# Repository Guidelines

## Project Structure & Module Organization
- `app.py` hosts the Flask server and routes.
- `flask_processor.py`, `AudioTranscript.py`, and `Audio_To_Minutes.py` implement the core pipeline (audio extraction, diarization, transcription, minutes generation).
- `templates/` and `static/` contain the web UI (HTML/CSS/JS).
- `tests/` contains pytest-based unit tests (e.g., `tests/test_app.py`).
- `uploads/` stores user uploads and generated outputs at runtime.
- `codecs/` is where FFmpeg binaries can live if not on PATH.
- `Video/` holds sample media files.

## Build, Test, and Development Commands
- `python -m venv venv` and `source venv/bin/activate` (or `venv\Scripts\activate` on Windows): create/activate a virtual env.
- `pip install -r requirements.txt`: install dependencies.
- `python app.py`: run the local Flask server (default `http://localhost:5000`).
- `pytest tests/`: run the test suite.
- `pytest tests/ --cov=. --cov-report=html`: run tests with coverage report.

## Coding Style & Naming Conventions
- Python style: 4-space indentation, PEP 8 conventions, and explicit imports.
- Naming: `snake_case` for functions/variables, `PascalCase` for classes, and `UPPER_SNAKE_CASE` for constants.
- Files: prefer lowercase with underscores (e.g., `audio_processor.py`).
- No formatter or linter is configured; keep changes consistent with existing style.

## Testing Guidelines
- Framework: `pytest` with `pytest-cov` for coverage.
- Test files follow `test_*.py` naming inside `tests/`.
- When adding features, add or update tests in the corresponding module test file.

## Commit & Pull Request Guidelines
- Git history currently shows a single commit (`"Primer commit"`), so no established convention exists. Use clear, imperative subject lines (e.g., `"Add SSE log buffering"`) and keep subjects under ~72 characters.
- PRs should include a concise description, the commands run (e.g., `pytest tests/`), and screenshots for UI changes in `templates/` or `static/`.

## Security & Configuration Notes
- Tokens and secrets belong in `.env` (not committed). Expect Hugging Face and Ollama tokens at runtime.
- Large media files and model artifacts should stay out of Git; use `uploads/` and local storage.

## Agent Workflow (Local Only)
- For any change made by the assistant, always run `git add` and then commit with:
  `git commit -m "CODEX: {comentario} yyyy_mm_dd_hh_mm"`.
- Never run `git push`, `git pull`, or `git fetch`. All work remains local on this machine.
