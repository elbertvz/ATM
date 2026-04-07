# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : validators.py
# Project      : Audio-to-Minutes
# Module       : Input Validators
# Description  :
#     Pure validation functions shared across the Flask web interface,
#     Tkinter GUI, and core processing engine. No framework dependencies.
# ==========================================================================================

"""
Input validation utilities for Audio-to-Minutes.

Contains pure functions for validating file extensions, HF tokens, and Ollama tokens.
All functions are stateless and have no framework dependencies.
"""

from typing import Tuple

# ---------------------------------------------------------------------------
# File extension constants
# ---------------------------------------------------------------------------

ALLOWED_EXTENSIONS = {
    'mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm',  # Video
    'wav', 'mp3', 'ogg', 'flac', 'm4a',                 # Audio
    'docx', 'md', 'txt'                                  # Documents
}

DOCUMENT_EXTENSIONS = {'docx', 'md', 'txt'}

EMAIL_MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024  # 20 MB


# ---------------------------------------------------------------------------
# File validators
# ---------------------------------------------------------------------------

def allowed_file(filename: str) -> bool:
    """Return True if the filename has a supported audio/video/document extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_result_file_type(filename: str) -> str:
    """Return a human-readable label for a processed result file."""
    fn = filename.lower()
    if '_resultado.mp3' in fn:
        return 'MP3 Audio'
    if '_resultado.wav' in fn:
        return 'WAV Audio'
    if fn.endswith('.csv'):
        return 'Diarization CSV'
    if '_raw.txt' in fn:
        return 'Raw Text'
    if fn.endswith('.docx'):
        return 'AI Minutes DOCX'
    if '_minuta.txt' in fn:
        return 'AI Minutes'
    if fn.endswith('.txt'):
        return 'Transcription TXT'
    return 'File'


# ---------------------------------------------------------------------------
# Token validators
# ---------------------------------------------------------------------------

def validate_hf_token(token: str) -> Tuple[bool, str]:
    """
    Validate the format of a Hugging Face authentication token.

    Checks are purely syntactic — no network call is made.

    Returns
    -------
    tuple[bool, str]
        (is_valid, message)
    """
    if not token or not token.strip():
        return False, "Empty token"
    token = token.strip()
    if token == 'insert_token_here':
        return False, "Example token not valid"
    if not token.startswith('hf_'):
        return False, "HF token must start with 'hf_'"
    if len(token) < 20:
        return False, "HF token too short"
    return True, "Valid token"


def validate_ollama_token(token: str) -> Tuple[bool, str]:
    """
    Validate the format of an Ollama authentication token.

    Returns
    -------
    tuple[bool, str]
        (is_valid, message)
    """
    if not token or not token.strip():
        return False, "Empty token"
    token = token.strip()
    if len(token) < 10:
        return False, "Token too short"
    return True, "Valid token"
