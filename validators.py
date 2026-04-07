# Compatibility shim — real implementation moved to src/core/validators.py
# Existing imports (from validators import ...) continue to work unchanged.
from src.core.validators import (
    ALLOWED_EXTENSIONS,
    DOCUMENT_EXTENSIONS,
    EMAIL_MAX_ATTACHMENT_BYTES,
    allowed_file,
    get_result_file_type,
    validate_hf_token,
    validate_ollama_token,
)

__all__ = [
    'ALLOWED_EXTENSIONS', 'DOCUMENT_EXTENSIONS', 'EMAIL_MAX_ATTACHMENT_BYTES',
    'allowed_file', 'get_result_file_type', 'validate_hf_token', 'validate_ollama_token',
]
