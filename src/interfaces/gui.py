# ---
# jupyter:
#   jupytext:
#     cell_metadata_filter: -all
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.18.1
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %%
# ==================== MODULE METADATA & DOCSTRING ====================
# %%
# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : atm_gui.py
# Project      : Audio-to-Minutes
# Module       : Graphical User Interface (Tkinter)
# Dataset      : Audio / Video files (user-provided)
# Location     : C:\Users\evillarreal\OneDrive - Infinite Computer Solutions (India) Limited\Documents\08 GitHub\meeting-minutes-app\atm_gui.py
# Create Date  : 2026-01-14
# Description  :
#     Tkinter-based graphical interface and controller layer for the
#     Audio-to-Minutes application. This module provides:
#
#       - File selection and configuration UI
#       - Token management and validation (HuggingFace & Ollama)
#       - Real-time execution logging
#       - Background-thread orchestration of the transcription pipeline
#       - Optional AI-based meeting minutes generation via Ollama
#
#     This file represents the Presentation and Controller layers of the
#     system. Core processing logic is delegated to AudioTranscriber
#     (AudioTranscript.py) and supporting service modules.
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-14   : Initial version.
#               Implemented full GUI, token management, threaded execution,
#               and AI minutes generation pipeline.
# ==========================================================================================


# %%
"""
Audio-to-Minutes GUI Controller.

This module implements the graphical user interface and the controller layer
for the Audio-to-Minutes application. It provides a Tkinter-based front end that
allows users to select audio or video files, configure transcription models,
manage API tokens, and execute the full transcription and diarization pipeline
with optional AI-generated meeting minutes.

The module acts as the orchestration layer between the user interface and the
core processing engine implemented in ``AudioTranscript.AudioTranscriber``.
All heavy processing (audio extraction, diarization, transcription, and AI
minutes generation) is executed in background threads to ensure the GUI remains
responsive.

Key responsibilities
--------------------
- Present file selection and configuration controls to the user.
- Validate and persist Hugging Face and Ollama API tokens via ``.env`` files.
- Launch and monitor the processing pipeline in a thread-safe manner.
- Stream progress and status messages to a live log panel.
- Display user-facing success and error dialogs.

This file represents the Presentation and Controller layers of the system.
No signal processing, diarization, transcription, or LLM logic is implemented
here; those responsibilities are delegated to backend service modules.

Main entry point
----------------
When executed as a script, this module starts the Tkinter GUI by invoking
``build_gui()``.
"""

# %%
# ==================== IMPORTS & GLOBALS ====================
# %%
import os
import threading
import logging
from datetime import datetime
import time

# GUI imports protected for Docker compatibility
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    GUI_AVAILABLE = True
except ImportError:
    GUI_AVAILABLE = False
    # Define mock classes to avoid NameErrors in headless environments
    class tk:
        class Text: pass
        class Tk: pass
        class StringVar: pass
        class BooleanVar: pass
        END = "end"

# Import core logic (decoupled from GUI)
from src.services.core_logic import (
    load_token_from_env,
    load_ollama_token_from_env,
    validate_hf_token,
    validate_ollama_token,
    save_tokens_to_env,
    generate_minutes_with_ollama
)

# Import the new AudioTranscriber class
from src.transcription.transcriber import AudioTranscriber


# %% [markdown]
# ------------------ Logging Configuration ------------------ #

# %%
# ==================== LOGGER HELPER ====================
# %%
def setup_logging():
    """
    Configure and initialize the logging system for the AudioToMinutes application.

    This function creates (if not already created) and returns a configured
    ``logging.Logger`` instance named ``"AudioToMinutes"``. The logger is set to
    ``DEBUG`` level and uses two handlers:

    - A file handler that writes detailed logs (DEBUG and above) to
      ``audio_to_minutes.log`` using UTF-8 encoding.
    - A console handler that outputs higher-level messages (INFO and above)
      to standard output.

    A timestamped log format is applied to both handlers. If the logger has
    already been configured, the existing instance is returned to prevent
    handler duplication.

    Returns
    -------
    logging.Logger
        A configured logger instance for the AudioToMinutes application,
        with file and console handlers attached.
    """
    logger = logging.getLogger('AudioToMinutes')
    logger.setLevel(logging.DEBUG)

    # Avoid handler duplication
    if logger.handlers:
        return logger

    # File handler
    file_handler = logging.FileHandler('audio_to_minutes.log', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # Format with timestamp
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# Initialize global logger
app_logger = setup_logging()


# %% [markdown]
# ------------------ Token Handling Functions ------------------ #

# %%
# ==================== TOKEN LOADING (ENV I/O) (MOVED TO core_logic.py) ====================
# %%
# def load_token_from_env() -> str:
#     """
#     Load the Hugging Face authentication token from a local ``.env`` file.
#
#     This function looks for a ``.env`` file located in the same directory as the
#     executing Python file. If the file exists, it attempts to load environment
#     variables using ``python-dotenv`` and retrieves the value associated with
#     the
#     ``HUGGINGFACE_TOKEN`` key.
#
#     If the file does not exist, the key is not defined, or any error occurs during
#     loading, an empty string is returned. The function never raises an exception.
#
#     Returns
#     -------
#     str
#         The Hugging Face authentication token if available; otherwise an empty
#         string.
#     """
#     env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
#     if os.path.exists(env_path):
#         try:
#             from dotenv import load_dotenv
#             load_dotenv(env_path)
#             token = os.getenv('HUGGINGFACE_TOKEN', '')
#             return token if token else ''
#         except Exception:
#             return ''
#     return ''


# %%
# def load_ollama_token_from_env() -> str:
#     """
#     Load the Ollama API key from a local ``.env`` file.
#
#     This function searches for a ``.env`` file located in the same directory as
#     the executing Python file. If found, it loads environment variables using
#     ``python-dotenv`` and retrieves the value associated with the
#     ``OLLAMA_API_KEY`` key.
#
#     If the file does not exist, the key is missing, or any error occurs while
#     loading the file, the function returns an empty string. The function is
#     designed to fail silently and never raise exceptions.
#
#     Returns
#     -------
#     str
#         The Ollama API key if available; otherwise an empty string.
#     """
#     env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
#     if os.path.exists(env_path):
#         try:
#             from dotenv import load_dotenv
#             load_dotenv(env_path)
#             token = os.getenv('OLLAMA_API_KEY', '')
#             return token if token else ''
#         except Exception:
#             return ''
#     return ''


# %%
# ==================== TOKEN VALIDATION (MOVED TO core_logic.py) ====================
# %%
# def validate_hf_token(token: str) -> tuple[bool, str]:
#     """
#     Validate the format of a Hugging Face authentication token.
#
#     This function performs a series of structural checks on the provided token
#     to determine whether it conforms to the expected Hugging Face token format.
#     The validation is purely syntactic and does not attempt to authenticate the
#     token against Hugging Face services.
#
#     The following checks are applied, in order:
#
#     - The token must not be empty or composed only of whitespace.
#     - The token must not be the placeholder value ``"insert_token_here"``.
#     - The token must start with the ``"hf_" heart prefix.
#     - The token must have a minimum length of 20 characters.
#
#     Parameters
#     ----------
#     token : str
#         The Hugging Face token string to validate.
#
#     Returns
#     -------
#     tuple[bool, str]
#         A tuple ``(is_valid, message)`` where ``is_valid`` indicates whether the
#         token passed all validation checks, and ``message`` contains a human-
#         readable description of the validation result.
#     """
#     if not token or not token.strip():
#         return False, "Empty token"
#
#     token = token.strip()
#
#     if token == 'insert_token_here':
#         return False, "Example token not valid"
#
#     if not token.startswith('hf_'):
#         return False, "HF token must start with 'hf_'"
#
#     if len(token) < 20:
#         return False, "HF token too short"
#
#     return True, "Valid token"


# %%
# def validate_ollama_token(token: str) -> tuple[bool, str]:
#     """
#     Validate the format of an Ollama API token.
#
#     This function performs basic structural validation on the provided token to
#     determine whether it meets the minimum requirements expected for an Ollama
#     API key. The validation is purely syntactic and does not attempt to verify
#     the token against the Ollama service.
#
#     The following checks are applied:
#
#     - The token must not be empty or contain only whitespace.
#     - The token must have a minimum length of 10 characters.
#
#     Parameters
#     ----------
#     token : str
#         The Ollama API token to validate.
#
#     Returns
#     -------
#     tuple[bool, str]
#         A tuple ``(is_valid, message)`` where ``is_valid`` indicates whether the
#         token passed validation and ``message`` provides a human-readable
#         explanation of the result.
#     """
#     if not token or not token.strip():
#         return False, "Empty token"
#
#     token = token.strip()
#
#     if len(token) < 10:
#         return False, "Token too short"
#
#     return True, "Valid token"


# %%
# ==================== TOKEN PERSISTENCE (.env WRITER) (MOVED TO core_logic.py) ====================
# %%
# def save_tokens_to_env(hf_token: str = None, ollama_token: str = None) -> tuple[bool, str]:
#     """
#     Persist Hugging Face and Ollama API tokens to a local ``.env`` file.
#
#     This function stores validated API tokens in a ``.env`` file located in the
#     same directory as the executing Python file. If the file already exists, a
#     backup copy with the ``.backup`` suffix is created before overwriting it.
#
#     If a token is not provided, the function preserves the currently stored
#     value (if any). Before writing, all tokens are validated using
#     ``validate_hf_token`` and ``validate_ollama_token`` to ensure they meet the
#     expected format.
#
#     The resulting ``.env`` file includes descriptive comments to guide users
#     and clarify the purpose of each token.
#
#     Parameters
#     ----------
#     hf_token : str, optional
#         The Hugging Face authentication token to save. If ``None`` or empty,
#         the existing stored token (if any) is retained.
#     ollama_token : str, optional
#         The Ollama API token to save. If ``None`` or empty, the existing stored
#         token (if any) is retained.
#
#     Returns
#     -------
#     tuple[bool, str]
#         A tuple ``(success, message)`` where ``success`` indicates whether the
#         tokens were successfully written to the ``.env`` file, and ``message``
#         provides a human-readable description of the outcome.
#     """
#     env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
#
#     # Read existing tokens
#     existing_hf = load_token_from_env()
#     existing_ollama = load_ollama_token_from_env()
#
#     # Use existing tokens if no new ones are provided
#     final_hf = hf_token.strip() if hf_token and hf_token.strip() and hf_token != 'insert_token_here' else existing_hf
#     final_ollama = ollama_token.strip() if ollama_token and ollama_token.strip() else existing_ollama
#
#     # Validate tokens before saving
#     if final_hf:
#         is_valid, msg = validate_hf_token(final_hf)
#         if not is_valid:
#             app_logger.warning(f"Invalid HF token: {msg}")
#             return False, f"Invalid HuggingFace token: {msg}"
#
#     if final_ollama:
#         is_valid, msg = validate_ollama_token(final_ollama)
#         if not is_valid:
#             app_logger.warning(f"Invalid Ollama token: {msg}")
#             return False, f"Invalid Ollama token: {msg}"
#
#     try:
#         # Create backup if previous .env exists
#         if os.path.exists(env_path):
#             backup_path = env_path + '.backup'
#             with open(env_path, 'r', encoding='utf-8') as f_in:
#                 with open(backup_path, 'w', encoding='utf-8') as f_out:
#                     f_out.write(f_in.read())
#
#         # Save tokens with explanatory comments
#         with open(env_path, 'w', encoding='utf-8') as f:
#             f.write('# Audio-to-Minutes Configuration\n')
#             f.write('# This file stores the API tokens required for operation\n\n')
#
#             if final_hf:
#                 f.write('# Hugging Face token (required for speaker diarization)\n')
#                 f.write('# Get it at: https://huggingface.co/settings/tokens\n')
#                 f.write(f'HUGGINGFACE_TOKEN={final_hf}\n\n')
#
#             if final_ollama:
#                 f.write('# Ollama token (optional for AI minutes generation)\n')
#                 f.write(f'OLLAMA_API_KEY={final_ollama}\n')
#
#         app_logger.info("Tokens saved to .env successfully")
#         return True, "Tokens saved successfully"
#     except Exception as e:
#         app_logger.error(f"Error saving tokens to .env: {e}")
#         return False, f"Error saving tokens: {e}"


# %% [markdown]
# ==================== AI MINUTES GENERATION (OLLAMA CLIENT) (MOVED TO core_logic.py) ====================
# %%
# def generate_minutes_with_ollama(
#     transcript_file: str,
#     ollama_token: str,
#     model: str = "qwen3-vl:235b",
#     log_widget: tk.Text = None
# ) -> str:
#     """
#     Generate detailed meeting minutes from a transcription using Ollama.
#
#     This function reads a text transcription file, sends its contents to an
#     Ollama large language model, and streams back AI-generated meeting minutes
#     in Markdown format. The result is written to a new file with the suffix
#     ``_minuta.txt`` appended to the original transcription filename.
#
#     The function supports optional real-time progress logging through a
#     ``tk.Text`` widget and uses the Ollama Python client to communicate with
#     the Ollama API using a Bearer token.
#
#     Parameters
#     ----------
#     transcript_file : str
#         Path to the ``.txt`` file containing the transcription text.
#     ollama_token : str
#         Ollama API authentication token used to authorize requests.
#     model : str, optional
#         Name of the Ollama model to use for generation. Defaults to
#         ``"qwen3-vl:235b"``.
#     log_widget : tk.Text, optional
#         Optional Tkinter text widget used to display real-time progress and
#         status messages during generation.
#
#     Returns
#     -------
#     str
#         Path to the generated minutes file (``*_minuta.txt``) containing the
#         AI-produced meeting minutes in Markdown format.
#
#     Raises
#     ------
#     ImportError
#         If the ``ollama`` Python package is not installed.
#     FileNotFoundError
#         If the transcription file does not exist.
#     Exception
#         If a connection error occurs or if the Ollama API fails during
#         generation.
#     """
#     try:
#         from ollama import Client
#     except ImportError:
#         error_msg = "Library 'ollama' not installed. Install it with: pip install ollama"
#         app_logger.error(error_msg)
#         if log_widget:
#             append_log(log_widget, f"ERROR: {error_msg}")
#         raise ImportError(error_msg)
#
#     app_logger.info(f"Generating minutes with Ollama (model: {model})")
#     if log_widget:
#         append_log(log_widget, f"Generating minutes with AI (model: {model})...")
#
#     # Read transcription
#     if not os.path.exists(transcript_file):
#         raise FileNotFoundError(f"Transcription file not found: {transcript_file}")
#
#     with open(transcript_file, 'r', encoding='utf-8') as f:
#         transcription = f.read()
#
#     app_logger.info(f"Transcription read: {len(transcription)} characters")
#     if log_widget:
#         append_log(log_widget, f"Transcription loaded: {len(transcription)} characters")
#
#     # Configure Ollama client
#     try:
#         client = Client(
#             host="https://ollama.com",
#             headers={'Authorization': f'Bearer {ollama_token}'}
#         )
#     except Exception as e:
#         error_msg = f"Error connecting to Ollama: {str(e)}"
#         app_logger.error(error_msg)
#         if log_widget:
#             append_log(log_widget, f"ERROR: {error_msg}")
#         raise
#
#     # Prepare message
#     messages = [
#         {
#             'role': 'user',
#             'content': f'I want you to make detailed minutes of this transcription in English and in MD format: {transcription}',
#         },
#     ]
#
#     # Generate minutes with streaming
#     app_logger.info("Starting generation with Ollama...")
#     if log_widget:
#         append_log(log_widget, "Generating minutes (this may take several minutes)...")
#
#     minutes_content = ""
#     try:
#         for part in client.chat(model, messages=messages, stream=True):
#             chunk = part['message']['content']
#             minutes_content += chunk
#
#             # Log progress every 100 characters (commented out to avoid log spam)
#             #if len(minutes_content) % 100 == 0 and log_widget:
#             #    append_log(log_widget, f"Generating... ({len(minutes_content)} characters)")
#
#     except Exception as e:
#         error_msg = f"Error during generation with Ollama: {str(e)}"
#         app_logger.error(error_msg)
#         if log_widget:
#             append_log(log_widget, f"ERROR: {error_msg}")
#         raise
#
#     # Save minutes
#     output_file = transcript_file.replace('.txt', '_minuta.txt')
#     with open(output_file, 'w', encoding='utf-8') as f:
#         f.write(minutes_content)
#
#     app_logger.info(f"Minutes generated: {output_file} ({len(minutes_content)} characters)")
#     if log_widget:
#         append_log(log_widget, f"✅ Minutes saved to: {output_file}")
#
#     return output_file


# %% [markdown]
# ==================== GUI LOGGING UTILITIES ====================

# %%
def append_log(text_widget: tk.Text, message: str, include_timestamp: bool = True) -> None:
    """
    Append a log message to a Tkinter text widget in a thread-safe manner.

    This function formats and appends a log message to a ``tk.Text`` widget,
    optionally prefixing it with a timestamp. The insertion is scheduled via
    ``text_widget.after`` to ensure safe execution when called from background
    threads.

    In addition to updating the UI, the message is also written to the
    application log using ``app_logger``.

    Parameters
    ----------
    text_widget : tk.Text
        The Tkinter text widget where the log message will be displayed.
    message : str
        The message to append to the log output.
    include_timestamp : bool, optional
        Whether to prepend the message with a timestamp in ``HH:MM:SS`` format.
        Defaults to ``True``.

    Returns
    -------
    None
        This function does not return a value.
    """
    # Add timestamp to message if requested
    if include_timestamp:
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}"
    else:
        formatted_message = message

    # Log to file
    app_logger.info(message)

    def _append():
        text_widget.configure(state="normal")
        text_widget.insert(tk.END, formatted_message + "\n")
        text_widget.see(tk.END)
        text_widget.configure(state="disabled")

    text_widget.after(0, _append)


# %% [markdown]
# ==================== CORE PROCESSING ORCHESTRATION ====================

# %%
def process_file(
    root: tk.Tk,
    log_widget: tk.Text,
    file_path: str,
    whisper_model: str,
    hf_token: str,
    ollama_token: str = "",
    generate_minutes: bool = False,
    ollama_model: str = "qwen3-vl:235b"
) -> None:
    """
    Run the end-to-end Audio-to-Minutes workflow for a selected media file.

    This function orchestrates the full GUI-driven pipeline using
    ``AudioTranscriber`` from ``AudioTranscript.py``. It detects whether the
    input is a video or audio file, performs the appropriate processing steps,
    and reports progress to the GUI log widget. Optionally, it generates meeting
    minutes with Ollama after transcription.

    Workflow (high level)
    ---------------------
    1. Validate the Hugging Face token (required for diarization).
    2. Persist tokens to a local ``.env`` file for future runs.
    3. Create an ``AudioTranscriber`` instance configured for GUI usage.
    4. Detect the input media type by file extension:
       - Video: extract audio (MP3/WAV), diarize, and transcribe.
       - Audio: diarize and transcribe.
    5. Optionally generate minutes (Markdown) via Ollama using the transcript.
    6. Log a summary (start/end/duration) and display a completion dialog.

    The function is designed to be resilient in the GUI context: it logs errors,
    shows user-facing dialogs via Tkinter, and avoids crashing the UI loop.

    Parameters
    ----------
    root : tk.Tk
        The main Tkinter application window. Used to schedule UI dialogs via
        ``root.after``.
    log_widget : tk.Text
        Tkinter text widget where progress and status messages are appended.
    file_path : str
        Path to the input media file to process (audio or video).
    whisper_model : str
        Whisper model identifier to be used by ``AudioTranscriber`` for
        transcription.
    hf_token : str
        Hugging Face token used for speaker diarization. If empty/invalid, the
        function falls back to the ``HUGGINGFACE_TOKEN`` environment variable.
    ollama_token : str, optional
        Ollama API token used only when ``generate_minutes`` is ``True``.
        Defaults to an empty string.
    generate_minutes : bool, optional
        If ``True``, generate AI minutes from the transcript using Ollama after
        transcription completes. Defaults to ``False``.
    ollama_model : str, optional
        Ollama model name to use when generating minutes. Defaults to
        ``"qwen3-vl:235b"``.

    Returns
    -------
    None
        This function does not return a value. It logs progress, writes output
        files through ``AudioTranscriber``, and optionally writes minutes via
        Ollama.

    Raises
    ------
    None
        Exceptions are caught internally and reported via logging, the GUI log
        widget, and Tkinter error dialogs. The function may return early in case
        of validation failures or unsupported file formats.
    """
    # Start total time measurement
    start_time = time.time()
    start_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    app_logger.info("="*60)
    app_logger.info(f"Starting processing - {start_timestamp}")
    app_logger.info("="*60)

    try:
        append_log(log_widget, f"Selected file: {file_path}")
        append_log(log_widget, f"Whisper model: {whisper_model}")

        # Validate Hugging Face token
        final_hf_token = hf_token.strip() or os.getenv("HUGGINGFACE_TOKEN")
        if not final_hf_token or final_hf_token == "insert_token_here":
            append_log(log_widget, "ERROR: No valid Hugging Face token found.")
            append_log(log_widget, "Configure the HUGGINGFACE_TOKEN environment variable or enter the token in the field.")
            return
        else:
            append_log(log_widget, "Hugging Face token configured correctly.")

        # Save tokens for future executions
        save_tokens_to_env(hf_token=final_hf_token, ollama_token=ollama_token if ollama_token else None)

        # Create callback function for the logger
        def logger_callback(message: str):
            append_log(log_widget, message)

        # Create transcriber instance with progress disabled for GUI
        append_log(log_widget, "Initializing AudioTranscriber...")
        transcriber = AudioTranscriber(
            hf_token=final_hf_token,
            whisper_model=whisper_model,
            use_progress_bars=False,  # Disable progress bars in GUI
            logger_callback=logger_callback  # Pass callback to send messages to log
        )

        # Determine file type
        file_ext = os.path.splitext(file_path)[1].lower()

        # Process according to file type
        if file_ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm']:
            append_log(log_widget, "VIDEO file detected. Starting full processing...")
            result = transcriber.process_video(file_path, show_output=False)
            append_log(log_widget, f"MP3 audio generated: {result['mp3_file']}")
            append_log(log_widget, f"WAV audio generated: {result['wav_file']}")
            append_log(log_widget, f"Diarization saved to: {result['csv_file']}")
            append_log(log_widget, f"Transcription saved to: {result['txt_file']}")
        elif file_ext in ['.wav', '.mp3', '.ogg', '.flac', '.m4a']:
            append_log(log_widget, "AUDIO file detected. Starting processing...")
            result = transcriber.process_audio(file_path, show_output=False)
            append_log(log_widget, f"Diarization saved to: {result['csv_file']}")
            append_log(log_widget, f"Transcription saved to: {result['txt_file']}")
        else:
            append_log(log_widget, f"ERROR: Unsupported file format: {file_ext}")
            append_log(log_widget, "Supported formats: .mp4, .avi, .mov, .mkv, .wav, .mp3")
            return

        # Generate minutes with Ollama if enabled
        if generate_minutes and ollama_token:
            try:
                append_log(log_widget, "="*50, include_timestamp=False)
                append_log(log_widget, "GENERATING MINUTES WITH AI", include_timestamp=False)
                append_log(log_widget, "="*50, include_timestamp=False)

                minuta_file = generate_minutes_with_ollama(
                    transcript_file=result['txt_file'],
                    ollama_token=ollama_token,
                    model=ollama_model,
                    log_callback=lambda msg: append_log(log_widget, msg)
                )

                append_log(log_widget, f"Minutes generated: {minuta_file}")

            except Exception as e:
                error_msg = f"Error generating minutes: {str(e)}"
                app_logger.error(error_msg)
                append_log(log_widget, f"ERROR: {error_msg}")
                # Don't interrupt the process, just log the error

        # Calculate total execution time
        end_time = time.time()
        total_duration = end_time - start_time
        end_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Format duration as HH:MM:SS
        hours = int(total_duration // 3600)
        minutes = int((total_duration % 3600) // 60)
        seconds = int(total_duration % 60)
        duration_formatted = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        append_log(log_widget, "=========================================", include_timestamp=False)
        append_log(log_widget, "PROCESS COMPLETED SUCCESSFULLY", include_timestamp=False)
        append_log(log_widget, "=========================================", include_timestamp=False)
        append_log(log_widget, f"Start: {start_timestamp}")
        append_log(log_widget, f"End: {end_timestamp}")
        append_log(log_widget, f"Total duration: {duration_formatted} (HH:MM:SS)")
        append_log(log_widget, "=========================================", include_timestamp=False)

        app_logger.info("="*60)
        app_logger.info(f"Process completed - Duration: {duration_formatted}")
        app_logger.info("="*60)

        # Final popup message
        def show_done():
            messagebox.showinfo("Audio-to-Minutes",
                f"Process completed successfully.\n\nTotal duration: {duration_formatted}")
        root.after(0, show_done)

    except ValueError as e:
        error_msg = str(e)
        app_logger.error(f"Validation error: {error_msg}")
        append_log(log_widget, f"Validation ERROR: {error_msg}")

        # Calculate time until error
        error_time = time.time()
        error_duration = error_time - start_time
        app_logger.error(f"Process interrupted after {error_duration:.2f} seconds")

        def show_error():
            messagebox.showerror("Audio-to-Minutes", f"Validation error:\n{error_msg}")
        root.after(0, show_error)

    except FileNotFoundError as e:
        error_msg = str(e)
        app_logger.error(f"File not found: {error_msg}")
        append_log(log_widget, f"ERROR: File not found: {error_msg}")

        # Calculate time until error
        error_time = time.time()
        error_duration = error_time - start_time
        app_logger.error(f"Process interrupted after {error_duration:.2f} seconds")

        def show_error():
            messagebox.showerror("Audio-to-Minutes", f"File not found:\n{error_msg}")
        root.after(0, show_error)

    except Exception as e:
        error_msg = str(e)
        app_logger.exception(f"Error during processing: {error_msg}")
        append_log(log_widget, f"ERROR during processing: {error_msg}")

        import traceback
        traceback_str = traceback.format_exc()
        append_log(log_widget, f"Error details:\n{traceback_str}")

        # Calculate time until error
        error_time = time.time()
        error_duration = error_time - start_time
        app_logger.error(f"Process interrupted after {error_duration:.2f} seconds")

        def show_error():
            messagebox.showerror("Audio-to-Minutes", f"An error occurred:\n{error_msg}")
        root.after(0, show_error)


# %%
# ==================== THREAD & WORKFLOW CONTROLLER ====================
# %%
def start_processing(
    root: tk.Tk,
    log_widget: tk.Text,
    file_var: tk.StringVar,
    model_var: tk.StringVar,
    hf_token_var: tk.StringVar,
    ollama_token_var: tk.StringVar,
    generate_minutes_var: tk.BooleanVar,
    ollama_model_var: tk.StringVar
) -> None:
    """
    Start the Audio-to-Minutes processing workflow in a background thread.

    This function collects user inputs from Tkinter ``StringVar``/``BooleanVar``
    instances, validates required configuration (notably the Hugging Face token),
    optionally validates the Ollama token when AI minutes generation is enabled,
    persists tokens to a local ``.env`` file, and launches ``process_file`` on a
    separate daemon thread.

    Running the processing in a background thread prevents the Tkinter main loop
    from freezing while long-running operations (audio extraction, diarization,
    transcription, and optional minutes generation) are executed.

    Parameters
    ----------
    root : tk.Tk
        The main Tkinter application window. Used by downstream functions to
        schedule UI-safe dialogs via ``root.after``.
    log_widget : tk.Text
        Tkinter text widget used to display progress and status messages.
    file_var : tk.StringVar
        Tkinter variable containing the path to the selected input media file.
    model_var : tk.StringVar
        Tkinter variable containing the Whisper model identifier to use.
    hf_token_var : tk.StringVar
        Tkinter variable containing the Hugging Face token (required for
        diarization).
    ollama_token_var : tk.StringVar
        Tkinter variable containing the Ollama API token (optional; used only
        when minutes generation is enabled).
    generate_minutes_var : tk.BooleanVar
        Tkinter variable indicating whether AI minutes generation should be
        attempted.
    ollama_model_var : tk.StringVar
        Tkinter variable containing the Ollama model name to use when generating
        minutes.

    Returns
    -------
    None
        This function does not return a value. It may display Tkinter dialogs for
        validation issues and will start a background thread when validation
        succeeds.

    Notes
    -----
    - The Hugging Face token is mandatory. If missing or invalid, processing is
      not started and an error dialog is shown.
    - The Ollama token is optional. If minutes generation is enabled but the
      token is missing/invalid, the function disables minutes generation and
      continues with transcription only.
    - ``process_file`` is executed on a daemon thread. Daemon threads will not
      prevent program termination if the main thread exits.
    """
    file_path = file_var.get().strip()
    if not file_path:
        messagebox.showwarning("Audio-to-Minutes", "Please select an audio or video file first.")
        return

    whisper_model = model_var.get().strip()
    hf_token = hf_token_var.get().strip()
    ollama_token = ollama_token_var.get().strip()
    generate_minutes = generate_minutes_var.get()
    ollama_model = ollama_model_var.get().strip()

    # Validate Hugging Face token (REQUIRED)
    if not hf_token:
        messagebox.showerror(
            "Token Required",
            "Hugging Face token is REQUIRED for speaker diarization.\n\n"
            "Please:\n"
            "1. Get a token at: https://huggingface.co/settings/tokens\n"
            "2. Accept the model license at: https://huggingface.co/pyannote/speaker-diarization-3.1\n"
            "3. Enter the token in the corresponding field"
        )
        app_logger.warning("Processing attempt without HF token")
        return

    is_valid, msg = validate_hf_token(hf_token)
    if not is_valid:
        messagebox.showerror(
            "Invalid Token",
            f"The Hugging Face token is not valid: {msg}\n\n"
            "Verify that the token:\n"
            "- Starts with 'hf_'\n"
            "- Is a valid Hugging Face token\n"
            "- Is not the example placeholder"
        )
        app_logger.warning(f"Invalid HF token: {msg}")
        return

    # Validate Ollama token if minutes will be generated (OPTIONAL)
    if generate_minutes:
        if not ollama_token:
            messagebox.showwarning(
                "Ollama Token Required",
                "You have selected to generate minutes with AI, but there's no Ollama token.\n\n"
                "Transcription will be performed normally, but minutes will not be generated."
            )
            generate_minutes = False
            generate_minutes_var.set(False)
        else:
            is_valid, msg = validate_ollama_token(ollama_token)
            if not is_valid:
                messagebox.showwarning(
                    "Invalid Ollama Token",
                    f"The Ollama token is not valid: {msg}\n\n"
                    "Transcription will be performed normally, but minutes will not be generated."
                )
                generate_minutes = False
                generate_minutes_var.set(False)

    # Save valid tokens to .env
    success, save_msg = save_tokens_to_env(hf_token=hf_token, ollama_token=ollama_token)
    if success:
        app_logger.info("Tokens validated and saved")
    else:
        app_logger.warning(f"Error saving tokens: {save_msg}")

    # Launch thread
    thread = threading.Thread(
        target=process_file,
        args=(root, log_widget, file_path, whisper_model, hf_token),
        kwargs={
            'ollama_token': ollama_token,
            'generate_minutes': generate_minutes,
            'ollama_model': ollama_model
        },
        daemon=True
    )
    thread.start()


# %% [markdown]
# ==================== GUI CONSTRUCTION ====================

# %%
def build_gui() -> None:
    """
    Build and run the Tkinter GUI for the Audio-to-Minutes application.

    This function initializes the main Tkinter window, defines all GUI widgets
    (file selector, configuration inputs, validation indicators, action buttons,
    and log console), binds UI events (variable tracing and checkbox toggles),
    and starts the Tkinter main event loop.

    The GUI exposes the following user flow:

    - Select an input media file (audio or video).
    - Choose a Whisper model for transcription.
    - Provide a Hugging Face token (required for diarization).
    - Optionally enable AI minutes generation, provide an Ollama token, and
      select an Ollama model.
    - Launch the processing pipeline via ``start_processing``, which executes
      the workload in a background thread and logs progress to the UI.

    Token values for Hugging Face and Ollama are pre-loaded from a local
    ``.env`` file (if present) using ``load_token_from_env`` and
    ``load_ollama_token_from_env``. Real-time token validation is performed
    using ``validate_hf_token`` and ``validate_ollama_token``, with visual status
    indicators shown in the configuration panel.

    Returns
    -------
    None
        This function does not return a value. It blocks until the GUI window
        is closed (Tkinter main loop terminates).

    Notes
    -----
    - This function is responsible for the application's presentation layer.
      Processing is delegated to ``start_processing`` and ultimately to
      ``process_file`` / ``AudioTranscriber``.
    - Some UI updates are driven via Tkinter variable tracing (``trace_add``),
      which triggers validation and enables/disables Ollama-related controls.
    """

    if not GUI_AVAILABLE:
        print("ERROR: GUI is not available in this environment (tkinter missing).")
        return

    app_logger.info("="*60)
    app_logger.info("Starting Audio-to-Minutes GUI")
    app_logger.info("="*60)

    root = tk.Tk()
    root.title("Audio-to-Minutes - GUI")
    root.geometry("700x500")

    # State variables
    file_var = tk.StringVar()
    model_var = tk.StringVar(value="base")
    hf_token_var = tk.StringVar(value=load_token_from_env())  # Pre-load HF token from .env
    ollama_token_var = tk.StringVar(value=load_ollama_token_from_env())  # Pre-load Ollama token from .env
    generate_minutes_var = tk.BooleanVar(value=False)
    ollama_model_var = tk.StringVar(value="qwen3-vl:235b")

    # ---- File selection frame ----
    frame_file = ttk.LabelFrame(root, text="Input file")
    frame_file.pack(fill="x", padx=10, pady=10)

    entry_file = ttk.Entry(frame_file, textvariable=file_var)
    entry_file.pack(side="left", fill="x", expand=True, padx=(10, 5), pady=5)

    def browse_file():
        path = filedialog.askopenfilename(
            title="Select an audio or video file",
            filetypes=(
                ("Video/Audio", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv *.wav *.mp3"),
                ("All files", "*.*"),
            )
        )
        if path:
            file_var.set(path)

    btn_browse = ttk.Button(frame_file, text="Browse...", command=browse_file)
    btn_browse.pack(side="right", padx=(5, 10), pady=5)

    # ---- Configuration frame ----
    frame_config = ttk.LabelFrame(root, text="Configuration")
    frame_config.pack(fill="x", padx=10, pady=5)

    # Whisper model
    lbl_model = ttk.Label(frame_config, text="Whisper Model:")
    lbl_model.grid(row=0, column=0, padx=10, pady=5, sticky="w")

    combo_model = ttk.Combobox(
        frame_config,
        textvariable=model_var,
        values=["tiny", "base", "small", "medium", "large"],
        state="readonly",
        width=15
    )
    combo_model.grid(row=0, column=1, padx=10, pady=5, sticky="w")

    # Hugging Face token
    lbl_hf_token = ttk.Label(frame_config, text="Hugging Face Token:")
    lbl_hf_token.grid(row=1, column=0, padx=10, pady=5, sticky="w")

    entry_hf_token = ttk.Entry(frame_config, textvariable=hf_token_var, show="*")
    entry_hf_token.grid(row=1, column=1, padx=10, pady=5, sticky="we")

    # Status label for HF token
    lbl_hf_status = ttk.Label(frame_config, text="", width=3)
    lbl_hf_status.grid(row=1, column=2, padx=5, pady=5, sticky="w")

    # Function to validate and update HF token visual indicator
    def validate_hf_token_ui(*args):
        """Validates the HF token and updates the visual indicator."""
        token = hf_token_var.get().strip()
        if not token:
            lbl_hf_status.configure(text="", foreground="black")
            return

        is_valid, msg = validate_hf_token(token)
        if is_valid:
            lbl_hf_status.configure(text="✓", foreground="green")
        else:
            lbl_hf_status.configure(text="✗", foreground="red")

    # Bind HF validation in real-time
    hf_token_var.trace_add("write", validate_hf_token_ui)

    # Checkbox to generate minutes with AI (ROW 2 - BEFORE Ollama fields)
    chk_generate_minutes = ttk.Checkbutton(
        frame_config,
        text="Generate minutes with AI",
        variable=generate_minutes_var
    )
    chk_generate_minutes.grid(row=2, column=0, columnspan=2, padx=10, pady=5, sticky="w")

    # Ollama token (ROW 3)
    lbl_ollama_token = ttk.Label(frame_config, text="Ollama Token:")
    lbl_ollama_token.grid(row=3, column=0, padx=10, pady=5, sticky="w")

    entry_ollama_token = ttk.Entry(frame_config, textvariable=ollama_token_var, show="*", state="disabled")
    entry_ollama_token.grid(row=3, column=1, padx=10, pady=5, sticky="we")

    # Status label for Ollama token
    lbl_ollama_status = ttk.Label(frame_config, text="", width=3)
    lbl_ollama_status.grid(row=3, column=2, padx=5, pady=5, sticky="w")

    # Ollama model (ROW 4)
    lbl_ollama_model = ttk.Label(frame_config, text="Ollama Model:")
    lbl_ollama_model.grid(row=4, column=0, padx=10, pady=5, sticky="w")

    combo_ollama_model = ttk.Combobox(
        frame_config,
        textvariable=ollama_model_var,
        values=["qwen3-vl:235b", "gpt-oss:120b", "llama3.2:90b", "mistral-large:123b"],
        state="disabled",  # Disabled by default
        width=20
    )
    combo_ollama_model.grid(row=4, column=1, padx=10, pady=5, sticky="w")

    # Function to validate and update Ollama token visual indicator
    def validate_ollama_token_ui(*args):
        """Validates the Ollama token and updates the visual indicator."""
        token = ollama_token_var.get().strip()
        if not token:
            lbl_ollama_status.configure(text="", foreground="black")
            return

        is_valid, msg = validate_ollama_token(token)
        if is_valid:
            lbl_ollama_status.configure(text="✓", foreground="green")
            # Auto-save valid token to .env
            save_tokens_to_env(ollama_token=token)
        else:
            lbl_ollama_status.configure(text="✗", foreground="red")

    # Function to enable/disable Ollama fields based on checkbox
    def toggle_ollama_fields(*args):
        """Enables or disables Ollama fields based on checkbox state."""
        if generate_minutes_var.get():
            # Checkbox checked → enable fields
            entry_ollama_token.configure(state="normal")
            combo_ollama_model.configure(state="readonly")
        else:
            # Checkbox unchecked → disable fields
            entry_ollama_token.configure(state="disabled")
            combo_ollama_model.configure(state="disabled")

    # Bind checkbox to enable function
    generate_minutes_var.trace_add("write", toggle_ollama_fields)

    # Bind Ollama validation in real-time
    ollama_token_var.trace_add("write", validate_ollama_token_ui)

    # Adjust columns
    frame_config.columnconfigure(1, weight=1)

    # Validate initial tokens (triggers visual indicators)
    validate_hf_token_ui()
    validate_ollama_token_ui()
    toggle_ollama_fields()  # Apply initial state of Ollama fields

    # ---- Buttons frame ----
    frame_buttons = ttk.Frame(root)
    frame_buttons.pack(fill="x", padx=10, pady=5)

    # IMPORTANT: log_text is defined below, but Python allows using it
    # in the lambda because it's resolved at runtime.
    btn_process = ttk.Button(
        frame_buttons,
        text="Process file",
        command=lambda: start_processing(
            root, log_text, file_var, model_var, hf_token_var,
            ollama_token_var, generate_minutes_var, ollama_model_var
        )
    )
    btn_process.pack(side="left", padx=10, pady=5)

    # ---- Log area ----
    frame_log = ttk.LabelFrame(root, text="Execution log")
    frame_log.pack(fill="both", expand=True, padx=10, pady=10)

    log_text = tk.Text(frame_log, wrap="word", state="disabled")
    log_text.pack(fill="both", expand=True, padx=10, pady=10)

    # Initial instruction
    append_log(log_text, "Welcome to Audio-to-Minutes GUI.")
    append_log(log_text, "Select a file, configure the model and click 'Process file'.")

    root.mainloop()

# %%
# >pylint atm_gui.py
# ************* Module atm_gui
# -----------------------------------
# Your code has been rated at 8.67/10

    # %%
# ==================== APPLICATION ENTRY POINT ====================
# %%
if __name__ == "__main__":
    if GUI_AVAILABLE:
        build_gui()
    else:
        print("GUI is not available in this environment (tkinter missing).")
        print("Please use the web interface (app.py) or CLI (AudioTranscript.py).")

# %%
