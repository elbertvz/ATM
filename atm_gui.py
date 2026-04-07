# Compatibility shim — real implementation moved to src/interfaces/gui.py
from src.interfaces.gui import (
    setup_logging,
    app_logger,
    load_token_from_env,
    load_ollama_token_from_env,
    validate_hf_token,
    validate_ollama_token,
    save_tokens_to_env,
    generate_minutes_with_ollama,
    append_log,
    process_file,
    start_processing,
    build_gui,
)

__all__ = [
    'setup_logging', 'app_logger',
    'load_token_from_env', 'load_ollama_token_from_env',
    'validate_hf_token', 'validate_ollama_token',
    'save_tokens_to_env', 'generate_minutes_with_ollama',
    'append_log', 'process_file', 'start_processing', 'build_gui',
]

if __name__ == "__main__":
    build_gui()
