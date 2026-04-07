# Compatibility shim — real implementation moved to src/services/core_logic.py
from src.services.core_logic import (
    setup_logging,
    app_logger,
    load_token_from_env,
    load_ollama_token_from_env,
    validate_hf_token,
    validate_ollama_token,
    save_tokens_to_env,
    generate_minutes_with_ollama,
    extract_text_from_document,
    convert_minutes_to_docx,
)

__all__ = [
    'setup_logging', 'app_logger',
    'load_token_from_env', 'load_ollama_token_from_env',
    'validate_hf_token', 'validate_ollama_token',
    'save_tokens_to_env', 'generate_minutes_with_ollama',
    'extract_text_from_document', 'convert_minutes_to_docx',
]
