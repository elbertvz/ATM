# Compatibility shim — real implementation moved to src/transcription/transcriber.py
from src.transcription.transcriber import AudioTranscriber, _log

__all__ = ['AudioTranscriber', '_log']
