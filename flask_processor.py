#!/usr/bin/env python
# coding: utf-8

# %%
# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : flask_processor.py
# Project      : Audio-to-Minutes
# Module       : Flask Processing Adapter
# DataSet      : Audio / Video files (user-provided)
# Location     : C:\Users\evillarreal\OneDrive - Infinite Computer Solutions (India) Limited\Documents\08 GitHub\meeting-minutes-app\flask_processor.py
# Create Date  : 2026-01-14
# Description  :
#     Flask integration layer for the Audio-to-Minutes processing pipeline.
#     This module provides a web-oriented adapter around the core
#     AudioTranscriber engine, enabling safe execution within a Flask
#     application context.
#
#     Responsibilities include:
#       - Adapting core processing workflows for HTTP-based execution
#       - Normalizing logging via callback-based, timestamped messages
#       - Disabling CLI-specific features (progress bars) for web usage
#       - Returning structured file-path results expected by Flask endpoints
#
#     This file represents a Service / Adapter layer and does not expose
#     HTTP routes directly. All media processing logic is delegated to
#     AudioTranscriber.
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-14   :
#              Initial version. Implemented FlaskAudioProcessor adapter with
#              callback-based logging and web-safe execution model.
# ==========================================================================================

# %%
"""
Flask integration layer for the Audio-to-Minutes processing pipeline.

This module defines a Flask-oriented wrapper around the core
``AudioTranscriber`` class, adapting the audio/video processing pipeline
for use in a web application context.

Its primary responsibilities include:
- Bridging the core transcription logic with Flask request workflows.
- Normalizing logging through callback-based, timestamped messages suitable
  for real-time streaming to a web UI.
- Managing file paths and return structures expected by HTTP endpoints.
- Disabling CLI-specific features (e.g., progress bars) in favor of
  asynchronous, server-driven execution.

This module does not define HTTP routes directly; instead, it provides
a service-layer abstraction consumed by the Flask application to
orchestrate media processing in background threads.

Notes
-----
- This module depends on ``AudioTranscriber`` for all core processing logic.
- It is designed to be stateless per request and safe to instantiate
  within a threaded Flask environment.
- Intended for web usage only; CLI workflows should rely on the
  AudioTranscriber interface directly.
"""
# %%
# ============================================= Imports ==============================================
# %%
import os
from typing import Dict, Callable, Optional
from AudioTranscript import AudioTranscriber

# %%
# ============================================ Public API ============================================
# %%
class FlaskAudioProcessor:
    """
    Flask-oriented wrapper around ``AudioTranscriber``.

    This class adapts the core Audio-to-Minutes processing engine for use in a
    Flask web application. It encapsulates the transcription pipeline while
    handling web-specific concerns such as asynchronous execution, structured
    logging via callbacks, and file-path management for uploaded media.

    The processor acts as a thin controller layer: it does not implement any
    signal-processing or machine-learning logic itself, but delegates all heavy
    computation to ``AudioTranscriber`` while translating progress and results
    into a form suitable for real-time web interfaces.

    Parameters
    ----------
    hf_token : str
        Hugging Face authentication token required for speaker diarization.
    whisper_model : str, optional
        Whisper model identifier used for transcription (default: ``"base"``).
    log_callback : callable, optional
        Callback function that receives log messages as strings. This is
        typically connected to a Server-Sent Events (SSE) stream or similar
        real-time logging mechanism in the web UI.

    Attributes
    ----------
    transcriber : AudioTranscriber
        Underlying transcription engine that performs audio extraction,
        diarization, and transcription.
    log_callback : callable or None
        Callback used to forward timestamped log messages to the Flask layer.

    Notes
    -----
    - Progress bars are explicitly disabled, as progress feedback is expected
      to be handled externally by the web interface.
    - All public methods are designed to be safely callable from background
      threads managed by Flask or a WSGI server.
    """
# ===================================== Construction and logging =====================================
    def __init__(
        self,
        hf_token: str,
        whisper_model: str = "base",
        log_callback: Optional[Callable[[str], None]] = None
    ):
        """
        Initialize the Flask-oriented audio processing controller.

        This constructor instantiates the underlying ``AudioTranscriber`` with
        configuration suitable for a web environment and binds an internal
        logging mechanism that forwards messages to the provided callback.
        All heavy processing is delegated to the transcriber, while this class
        focuses on orchestration and web integration.

        Parameters
        ----------
        hf_token : str
            Hugging Face authentication token used to load the speaker
            diarization pipeline.
        whisper_model : str, optional
            Whisper model to be used for speech-to-text transcription
            (default: ``"base"``).
        log_callback : callable, optional
            Function that receives log messages as strings. If provided, it is
            used to stream real-time status updates to the Flask web interface
            (e.g., via Server-Sent Events).

        Notes
        -----
        - Progress bars are disabled to avoid interference with web-based
          logging and asynchronous execution.
        - The internal logger automatically timestamps messages before
          forwarding them to the callback.
        """
        self.log_callback = log_callback

        # Create AudioTranscriber instance with our callback
        self.transcriber = AudioTranscriber(
            hf_token=hf_token,
            whisper_model=whisper_model,
            use_progress_bars=False,  # No progress bars for web interface
            logger_callback=self._log
        )

    def _log(self, message: str):
        """
        Forward log messages to the web interface with standardized timestamps.

        This method acts as an internal logging adapter between the
        ``AudioTranscriber`` and the Flask application. It ensures that all
        messages are consistently timestamped and routed through the
        configured logging callback when available.

        Parameters
        ----------
        message : str
            Log message generated by the processing pipeline.
        """
        if self.log_callback:
            from datetime import datetime

            # Add timestamp if not already present
            if not message.startswith('['):
                timestamp = datetime.now().strftime("%H:%M:%S")
                message = f"[{timestamp}] {message}"

            self.log_callback(message)
# ================================ High-level workflows (end-to-end) =================================
    def process_video(
        self,
        video_path: str,
        show_output: bool = False
    ) -> Dict[str, str]:
        """
        Process a video file through the full audio-to-transcript pipeline.

        This method orchestrates audio extraction, speaker diarization, and
        transcription for a video file, forwarding progress and results to
        the Flask logging interface.

        Parameters
        ----------
        video_path : str
            Absolute or relative path to the uploaded video file.
        show_output : bool, optional
            Whether to include the transcription text in the log output
            (default: False).

        Returns
        -------
        dict
            Dictionary containing paths to the generated artifacts:

            - ``mp3_file`` : str  
              Path to the extracted MP3 audio file.
            - ``wav_file`` : str  
              Path to the extracted WAV audio file.
            - ``csv_file`` : str  
              Path to the speaker diarization CSV.
            - ``txt_file`` : str  
              Path to the transcription text file.

        Raises
        ------
        Exception
            Propagates any exception raised during processing.
        """
        self._log("Processing video file...")

        try:
            result = self.transcriber.process_video(
                video_path=video_path,
                show_output=show_output
            )

            self._log(f"✅ MP3 audio: {os.path.basename(result['mp3_file'])}")
            self._log(f"✅ WAV audio: {os.path.basename(result['wav_file'])}")
            self._log(f"✅ Diarization CSV: {os.path.basename(result['csv_file'])}")
            self._log(f"✅ Transcription TXT: {os.path.basename(result['txt_file'])}")

            return result

        except Exception as e:
            self._log(f"❌ Error processing video: {str(e)}")
            raise

    def process_audio(
        self,
        audio_path: str,
        show_output: bool = False
    ) -> Dict[str, str]:
        """
        Process an audio file through speaker diarization and transcription.

        This method skips audio extraction and runs only the diarization and
        transcription stages, forwarding progress and results to the Flask
        logging interface.

        Parameters
        ----------
        audio_path : str
            Absolute or relative path to the uploaded audio file.
        show_output : bool, optional
            Whether to include the transcription text in the log output
            (default: False).

        Returns
        -------
        dict
            Dictionary containing paths to the generated artifacts:

            - ``csv_file`` : str  
              Path to the speaker diarization CSV file.
            - ``txt_file`` : str  
              Path to the transcription text file.

        Raises
        ------
        Exception
            Propagates any exception raised during processing.
        """
        self._log("Processing audio file...")

        try:
            result = self.transcriber.process_audio(
                audio_path=audio_path,
                show_output=show_output
            )

            self._log(f"✅ Diarization CSV: {os.path.basename(result['csv_file'])}")
            self._log(f"✅ Transcription TXT: {os.path.basename(result['txt_file'])}")

            return result

        except Exception as e:
            self._log(f"❌ Error processing audio: {str(e)}")
            raise
# =============================== Pipeline stages (atomic operations) ================================
    def extract_audio(self, video_path: str) -> tuple:
        """
        Extract audio tracks from a video file without further processing.

        This method performs only the audio extraction stage, generating both
        MP3 and WAV versions of the audio and reporting progress through the
        Flask logging callback.

        Parameters
        ----------
        video_path : str
            Absolute or relative path to the video file.

        Returns
        -------
        tuple
            A tuple ``(mp3_path, wav_path)`` containing the paths to the
            extracted MP3 and WAV audio files.

        Raises
        ------
        Exception
            Propagates any exception raised during audio extraction.
        """
        self._log("Extracting audio from video...")

        try:
            mp3_path, wav_path = self.transcriber.extract_audio(video_path)

            self._log(f"✅ MP3 extracted: {os.path.basename(mp3_path)}")
            self._log(f"✅ WAV extracted: {os.path.basename(wav_path)}")

            return mp3_path, wav_path

        except Exception as e:
            self._log(f"❌ Error extracting audio: {str(e)}")
            raise

    def diarize(self, audio_path: str, csv_output: Optional[str] = None) -> str:
        """
        Perform speaker diarization on an audio file.

        This method runs the diarization stage only, detecting speaker segments
        and exporting the results to a CSV file. Progress and status messages
        are forwarded to the Flask logging interface.

        Parameters
        ----------
        audio_path : str
            Absolute or relative path to the audio file.
        csv_output : str, optional
            Destination path for the diarization CSV file. If not provided,
            the output path is derived from the audio filename.

        Returns
        -------
        str
            Path to the generated diarization CSV file.

        Raises
        ------
        Exception
            Propagates any exception raised during diarization.
        """
        self._log("Starting speaker diarization...")

        try:
            csv_path = self.transcriber.diarize(audio_path, csv_output)

            self._log(f"✅ Diarization complete: {os.path.basename(csv_path)}")

            return csv_path

        except Exception as e:
            self._log(f"❌ Error during diarization: {str(e)}")
            raise

    def transcribe(
        self,
        audio_path: str,
        csv_path: str,
        txt_output: Optional[str] = None,
        show_output: bool = False
    ) -> str:
        """
        Transcribe an audio file using precomputed speaker diarization.

        This method performs transcription while assigning speaker labels
        based on an existing diarization CSV, producing a structured text
        transcript. Progress and status messages are forwarded to the Flask
        logging interface.

        Parameters
        ----------
        audio_path : str
            Absolute or relative path to the audio file.
        csv_path : str
            Path to the diarization CSV containing speaker segments.
        txt_output : str, optional
            Destination path for the transcription TXT file. If not provided,
            the output path is derived from the audio filename.
        show_output : bool, optional
            Whether to include the transcription text in the log output
            (default: False).

        Returns
        -------
        str
            Path to the generated transcription TXT file.

        Raises
        ------
        Exception
            Propagates any exception raised during transcription.
        """
        self._log("Starting transcription...")

        try:
            txt_path = self.transcriber.transcribe(
                audio_path=audio_path,
                csv_path=csv_path,
                txt_output=txt_output,
                show_output=show_output
            )

            self._log(f"✅ Transcription complete: {os.path.basename(txt_path)}")

            return txt_path

        except Exception as e:
            self._log(f"❌ Error during transcription: {str(e)}")
            raise
