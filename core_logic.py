# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : core_logic.py
# Project      : Audio-to-Minutes
# Module       : Core Logic & Utilities
# Description  :
#     Non-GUI core logic extracted from atm_gui.py to ensure Docker compatibility.
#     Contains token management, environment I/O, and AI minutes generation.
# ==========================================================================================

import os
import logging
from typing import Tuple, Optional, Callable
from datetime import datetime

# ==================== LOGGER CONFIGURATION ====================
def setup_logging():
    logger = logging.getLogger('AudioToMinutesCore')
    if logger.handlers:
        return logger
    
    logger.setLevel(logging.DEBUG)
    file_handler = logging.FileHandler('audio_to_minutes.log', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger

app_logger = setup_logging()

# ==================== TOKEN HANDLING ====================
def load_token_from_env() -> str:
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    if os.path.exists(env_path):
        try:
            from dotenv import load_dotenv
            load_dotenv(env_path)
            return os.getenv('HUGGINGFACE_TOKEN', '')
        except Exception:
            return ''
    return ''

def load_ollama_token_from_env() -> str:
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    if os.path.exists(env_path):
        try:
            from dotenv import load_dotenv
            load_dotenv(env_path)
            return os.getenv('OLLAMA_API_KEY', '')
        except Exception:
            return ''
    return ''

def validate_hf_token(token: str) -> Tuple[bool, str]:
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
    if not token or not token.strip():
        return False, "Empty token"
    token = token.strip()
    if len(token) < 10:
        return False, "Token too short"
    return True, "Valid token"

def save_tokens_to_env(hf_token: str = None, ollama_token: str = None) -> Tuple[bool, str]:
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    existing_hf = load_token_from_env()
    existing_ollama = load_ollama_token_from_env()

    final_hf = hf_token.strip() if hf_token and hf_token.strip() and hf_token != 'insert_token_here' else existing_hf
    final_ollama = ollama_token.strip() if ollama_token and ollama_token.strip() else existing_ollama

    if final_hf:
        is_valid, msg = validate_hf_token(final_hf)
        if not is_valid: return False, f"Invalid HuggingFace token: {msg}"

    if final_ollama:
        is_valid, msg = validate_ollama_token(final_ollama)
        if not is_valid: return False, f"Invalid Ollama token: {msg}"

    try:
        if os.path.exists(env_path):
            backup_path = env_path + '.backup'
            import shutil
            shutil.copy2(env_path, backup_path)

        with open(env_path, 'w', encoding='utf-8') as f:
            f.write('# Audio-to-Minutes Configuration')
            if final_hf:
                f.write(f'HUGGINGFACE_TOKEN={final_hf}')
            if final_ollama:
                f.write(f'OLLAMA_API_KEY={final_ollama}')
        return True, "Tokens saved successfully"
    except Exception as e:
        return False, f"Error saving tokens: {e}"

# ==================== AI MINUTES GENERATION ====================
def generate_minutes_with_ollama(
    transcript_file: str,
    ollama_token: str,
    model: str = "qwen3-vl:235b",
    log_callback: Optional[Callable[[str], None]] = None,
    template_file: Optional[str] = None
) -> str:
    try:
        from ollama import Client
    except ImportError:
        error_msg = "Library 'ollama' not installed."
        if log_callback: log_callback(f"ERROR: {error_msg}")
        raise ImportError(error_msg)

    if log_callback: log_callback(f"Generating minutes with AI (model: {model})...")

    if not os.path.exists(transcript_file):
        raise FileNotFoundError(f"Transcription file not found: {transcript_file}")

    with open(transcript_file, 'r', encoding='utf-8') as f:
        transcription = f.read()

    # Load template if provided
    template_content = None
    if template_file and os.path.exists(template_file):
        try:
            with open(template_file, 'r', encoding='utf-8') as f:
                template_content = f.read()
            if log_callback: log_callback("Using custom minutes template.")
        except Exception:
            pass

    try:
        client = Client(
            host="https://ollama.com",
            headers={'Authorization': f'Bearer {ollama_token}'}
        )
    except Exception as e:
        if log_callback: log_callback(f"ERROR: {str(e)}")
        raise

    if template_content:
        prompt = (
            f"I want you to make detailed meeting minutes of this transcription in MD format. "
            f"Use the following template as the structure for the minutes:\n\n"
            f"TEMPLATE:\n{template_content}\n\n"
            f"TRANSCRIPTION:\n{transcription}"
        )
    else:
        prompt = f'I want you to make detailed minutes of this transcription in English and in MD format: {transcription}'

    messages = [{'role': 'user', 'content': prompt}]

    minutes_content = ""
    try:
        for part in client.chat(model, messages=messages, stream=True):
            minutes_content += part['message']['content']
    except Exception as e:
        if log_callback: log_callback(f"ERROR: {str(e)}")
        raise

    output_file = transcript_file.replace('.txt', '_minuta.txt')
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(minutes_content)

    if log_callback: log_callback(f"✅ Minutes saved to: {os.path.basename(output_file)}")
    return output_file


# ==================== DOCUMENT TEXT EXTRACTION ====================
def extract_text_from_document(
    filepath: str,
    log_callback: Optional[Callable[[str], None]] = None
) -> str:
    """
    Extract plain text from a .txt, .md, .docx, or .rtf file.

    Saves the extracted text as <basename>_raw.txt alongside the source file
    and returns the path to that file.  The _raw.txt output is used as the
    transcript input for AI minutes generation, exactly like a Whisper
    transcript would be in the media pipeline.

    Parameters
    ----------
    filepath : str
        Absolute path to the source document.
    log_callback : callable, optional
        Receives status strings for SSE log streaming.

    Returns
    -------
    str
        Path to the saved _raw.txt file.
    """
    ext = os.path.splitext(filepath)[1].lower()
    text = ""

    if ext in ['.txt', '.md']:
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            text = f.read()
        if log_callback:
            log_callback(f"Read document as plain text ({ext}).")

    elif ext == '.docx':
        try:
            from docx import Document
        except ImportError:
            raise ImportError("Library 'python-docx' is not installed. Run: pip install python-docx")
        doc = Document(filepath)
        parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                row_text = '\t'.join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    parts.append(row_text)
        text = '\n'.join(parts)
        if log_callback:
            log_callback("Extracted text from DOCX document.")

    elif ext == '.rtf':
        try:
            from striprtf.striprtf import rtf_to_text
        except ImportError:
            raise ImportError("Library 'striprtf' is not installed. Run: pip install striprtf")
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            rtf_content = f.read()
        text = rtf_to_text(rtf_content)
        if log_callback:
            log_callback("Extracted text from RTF document.")

    else:
        raise ValueError(f"Unsupported document format: {ext}")

    raw_txt_path = os.path.splitext(filepath)[0] + '_raw.txt'
    with open(raw_txt_path, 'w', encoding='utf-8') as f:
        f.write(text)

    if log_callback:
        log_callback(f"Raw text saved to: {os.path.basename(raw_txt_path)}")
    return raw_txt_path


# ==================== RTF CONVERSION ====================
def convert_minutes_to_rtf(
    minuta_txt_path: str,
    log_callback: Optional[Callable[[str], None]] = None
) -> Optional[str]:
    """
    Convert a Markdown minutes file to RTF using pypandoc/Pandoc.

    Preserves headings, lists, bold/italic, and tables from the Markdown
    source.  Returns the RTF file path on success, or None if Pandoc is
    unavailable or conversion fails (so the caller can continue without RTF).

    Parameters
    ----------
    minuta_txt_path : str
        Path to the _minuta.txt (Markdown) file produced by Ollama.
    log_callback : callable, optional
        Receives status strings for SSE log streaming.

    Returns
    -------
    str or None
        Path to the generated .rtf file, or None on failure.
    """
    try:
        import pypandoc
    except ImportError:
        if log_callback:
            log_callback("Warning: 'pypandoc' not installed — RTF output skipped.")
        return None

    rtf_path = minuta_txt_path.replace('.txt', '.rtf')
    try:
        pypandoc.convert_file(minuta_txt_path, 'rtf', outputfile=rtf_path, format='markdown')
        if log_callback:
            log_callback(f"RTF minutes saved to: {os.path.basename(rtf_path)}")
        return rtf_path
    except Exception as e:
        if log_callback:
            log_callback(f"Warning: RTF conversion failed: {e}")
        return None
