#!/usr/bin/env python
# coding: utf-8

# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : test_audio_transcript.py
# Project      : Audio-to-Minutes
# Module       : Unit Tests for AudioTranscript
# Location     : tests/test_audio_transcript.py
# Create Date  : 2026-01-16
# Description  :
#     Comprehensive unit test suite for the AudioTranscript module, which provides
#     the object-oriented API for the Audio-to-Minutes transcription engine.
#
#     This test module validates:
#       - AudioTranscriber class initialization and configuration
#       - Token validation during instantiation
#       - Whisper model validation
#       - File existence checks for processing methods
#       - Proper delegation to underlying Audio_To_Minutes functions
#       - Error handling for invalid inputs
#
#     Heavy external dependencies (Whisper, PyAnnote, MoviePy) are mocked to
#     ensure fast, isolated unit tests that do not require GPU or network access.
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-16   :
#              Initial version. Created comprehensive test suite covering
#              AudioTranscriber class initialization, validation, and method
#              behavior with mocked dependencies.
# ==========================================================================================

"""
Unit Test Suite for AudioTranscript Module.

This module provides comprehensive unit tests for the ``AudioTranscript`` module,
which implements the object-oriented API for the Audio-to-Minutes transcription
system through the ``AudioTranscriber`` class.

The test suite is organized into logical sections:

1. **Initialization Tests**
   Validates the AudioTranscriber constructor behavior, including token
   validation, model validation, and default parameter handling.

2. **Token Validation Tests**
   Tests the validation logic for Hugging Face authentication tokens,
   ensuring proper rejection of invalid, empty, or placeholder tokens.

3. **Model Validation Tests**
   Verifies that only supported Whisper model names are accepted and
   that invalid model names raise appropriate errors.

4. **Method Tests**
   Tests individual methods of the AudioTranscriber class with mocked
   dependencies to verify correct delegation and error handling.

5. **Error Handling Tests**
   Validates that the class raises appropriate exceptions for various
   error conditions such as missing files and invalid configurations.

Running the Tests
-----------------
Execute all tests in this module using pytest:

    pytest tests/test_audio_transcript.py -v

Or run specific test classes:

    pytest tests/test_audio_transcript.py::TestAudioTranscriberInit -v

Dependencies
------------
- pytest
- unittest.mock
- os
- tempfile
"""

import pytest
import os
import sys
import tempfile
from unittest.mock import patch, MagicMock, PropertyMock

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from AudioTranscript import AudioTranscriber, _log


# ====================================== AUDIOTRANSCRIBER INIT ==========================================

class TestAudioTranscriberInit:
    """
    Test suite for AudioTranscriber class initialization.

    This class groups all unit tests related to the AudioTranscriber constructor.
    The tests verify that the class properly validates its configuration during
    instantiation and stores attributes correctly.

    The tests cover token validation, model validation, and optional parameter
    handling to ensure the transcriber is properly configured before use.
    """

    def test_init_with_valid_token(self):
        """
        Verify successful initialization with a valid Hugging Face token.

        When provided with a properly formatted Hugging Face token that starts
        with 'hf_' and has sufficient length, the constructor should complete
        without raising exceptions.

        Returns
        -------
        None
            Test passes if initialization succeeds without errors.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model="base"
        )
        assert transcriber.hf_token == "hf_validtokenexampletest123456789"
        assert transcriber.whisper_model == "base"

    def test_init_with_empty_token_raises_error(self):
        """
        Verify that empty token raises ValueError.

        An empty string token should be rejected during initialization
        with a clear error message explaining the issue.

        Returns
        -------
        None
            Test passes if ValueError is raised for empty token.
        """
        with pytest.raises(ValueError) as exc_info:
            AudioTranscriber(hf_token="", whisper_model="base")
        assert "Invalid Hugging Face token" in str(exc_info.value)

    def test_init_with_none_token_raises_error(self):
        """
        Verify that None token raises ValueError.

        A None value for the token should be rejected with an appropriate
        error message.

        Returns
        -------
        None
            Test passes if ValueError is raised for None token.
        """
        with pytest.raises(ValueError) as exc_info:
            AudioTranscriber(hf_token=None, whisper_model="base")
        assert "Invalid Hugging Face token" in str(exc_info.value)

    def test_init_with_placeholder_token_raises_error(self):
        """
        Verify that placeholder token raises ValueError.

        The placeholder value 'insert_token_here' should be explicitly
        rejected to prevent accidental use of example code without
        proper configuration.

        Returns
        -------
        None
            Test passes if ValueError is raised for placeholder token.
        """
        with pytest.raises(ValueError) as exc_info:
            AudioTranscriber(hf_token="insert_token_here", whisper_model="base")
        assert "Invalid Hugging Face token" in str(exc_info.value)

    def test_init_with_invalid_model_raises_error(self):
        """
        Verify that invalid Whisper model raises ValueError.

        Model names not in the supported list (tiny, base, small, medium,
        large) should be rejected with an error listing valid options.

        Returns
        -------
        None
            Test passes if ValueError is raised for invalid model.
        """
        with pytest.raises(ValueError) as exc_info:
            AudioTranscriber(
                hf_token="hf_validtokenexampletest123456789",
                whisper_model="invalid_model"
            )
        assert "Invalid Whisper model" in str(exc_info.value)

    def test_init_default_model(self):
        """
        Verify that default Whisper model is 'base'.

        When no whisper_model is specified, the default value should
        be 'base' as documented in the constructor.

        Returns
        -------
        None
            Test passes if default model is 'base'.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789"
        )
        assert transcriber.whisper_model == "base"

    def test_init_default_progress_bars(self):
        """
        Verify that default use_progress_bars is True.

        By default, progress bars should be enabled unless explicitly
        disabled by the caller.

        Returns
        -------
        None
            Test passes if default use_progress_bars is True.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789"
        )
        assert transcriber.use_progress_bars is True

    def test_init_disable_progress_bars(self):
        """
        Verify that progress bars can be disabled.

        When use_progress_bars=False is passed, the instance should
        store this setting for use during processing.

        Returns
        -------
        None
            Test passes if progress bars are disabled.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            use_progress_bars=False
        )
        assert transcriber.use_progress_bars is False

    def test_init_with_logger_callback(self):
        """
        Verify that logger callback is stored correctly.

        When a logger_callback is provided, it should be stored for
        use during processing operations.

        Returns
        -------
        None
            Test passes if callback is stored correctly.
        """
        callback = MagicMock()
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            logger_callback=callback
        )
        assert transcriber.logger_callback == callback


# ======================================== MODEL VALIDATION =============================================

class TestModelValidation:
    """
    Test suite for Whisper model validation.

    This class contains tests that verify the AudioTranscriber correctly
    validates Whisper model names during initialization. Only the officially
    supported model names should be accepted.

    The tests ensure comprehensive coverage of all valid models and common
    invalid inputs.
    """

    @pytest.mark.parametrize("model", ["tiny", "base", "small", "medium", "large"])
    def test_valid_models_accepted(self, model):
        """
        Verify that all valid Whisper models are accepted.

        Each of the officially supported Whisper model names should be
        accepted without raising any errors.

        Parameters
        ----------
        model : str
            The Whisper model name to test.

        Returns
        -------
        None
            Test passes if the model is accepted.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model=model
        )
        assert transcriber.whisper_model == model

    @pytest.mark.parametrize("model", [
        "TINY", "Base", "SMALL",  # Wrong case
        "extra-large", "huge",     # Non-existent
        "", "   ",                  # Empty/whitespace
        "base.en", "tiny.en"       # Language-specific variants
    ])
    def test_invalid_models_rejected(self, model):
        """
        Verify that invalid Whisper model names are rejected.

        Model names that are not in the exact supported list should
        raise a ValueError with an appropriate message.

        Parameters
        ----------
        model : str
            The invalid model name to test.

        Returns
        -------
        None
            Test passes if ValueError is raised.
        """
        with pytest.raises(ValueError) as exc_info:
            AudioTranscriber(
                hf_token="hf_validtokenexampletest123456789",
                whisper_model=model
            )
        assert "Invalid Whisper model" in str(exc_info.value)


# ======================================== TOKEN VALIDATION =============================================

class TestTokenValidation:
    """
    Test suite for Hugging Face token validation.

    This class contains tests that verify the AudioTranscriber correctly
    validates Hugging Face authentication tokens during initialization.
    Tokens must meet specific format requirements to be accepted.

    The tests cover various invalid token formats and edge cases.
    """

    def test_token_must_start_with_hf_prefix(self):
        """
        Verify that tokens without 'hf_' prefix are rejected.

        Hugging Face tokens must start with the 'hf_' prefix. Tokens
        without this prefix should be rejected.

        Returns
        -------
        None
            Test passes if ValueError is raised for missing prefix.
        """
        with pytest.raises(ValueError):
            AudioTranscriber(
                hf_token="validtokenbutnoprefix123456789",
                whisper_model="base"
            )

    def test_token_minimum_length(self):
        """
        Verify that short tokens are rejected.

        Tokens must have a minimum length to be considered valid.
        Very short tokens should be rejected even if they have the
        correct prefix.

        Returns
        -------
        None
            Test passes if ValueError is raised for short token.
        """
        with pytest.raises(ValueError):
            AudioTranscriber(
                hf_token="hf_short",
                whisper_model="base"
            )

    def test_whitespace_only_token_rejected(self):
        """
        Verify that whitespace-only tokens are rejected.

        Tokens consisting only of whitespace characters should be
        treated as empty and rejected.

        Returns
        -------
        None
            Test passes if ValueError is raised for whitespace token.
        """
        with pytest.raises(ValueError):
            AudioTranscriber(
                hf_token="   \t\n  ",
                whisper_model="base"
            )


# ========================================= PROCESS VIDEO ==============================================

class TestProcessVideo:
    """
    Test suite for the process_video method.

    This class contains tests for the AudioTranscriber.process_video method,
    which orchestrates the full video-to-transcript pipeline. The tests use
    mocking to avoid requiring actual video files or heavy dependencies.

    The tests verify correct file validation, error handling, and proper
    delegation to underlying processing functions.
    """

    def test_process_video_file_not_found(self):
        """
        Verify that process_video raises FileNotFoundError for missing files.

        When the specified video file does not exist, the method should
        raise a FileNotFoundError with a descriptive message.

        Returns
        -------
        None
            Test passes if FileNotFoundError is raised.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model="base"
        )
        with pytest.raises(FileNotFoundError) as exc_info:
            transcriber.process_video("/nonexistent/path/video.mp4")
        assert "not found" in str(exc_info.value).lower()

    def test_process_video_invalid_extension(self):
        """
        Verify that process_video raises ValueError for unsupported formats.

        When provided with a file that has an unsupported extension,
        the method should raise a ValueError listing supported formats.

        Returns
        -------
        None
            Test passes if ValueError is raised for invalid extension.
        """
        # Create a temporary file with invalid extension
        with tempfile.NamedTemporaryFile(suffix='.xyz', delete=False) as f:
            temp_path = f.name

        try:
            transcriber = AudioTranscriber(
                hf_token="hf_validtokenexampletest123456789",
                whisper_model="base"
            )
            with pytest.raises(ValueError) as exc_info:
                transcriber.process_video(temp_path)
            assert "Unsupported video format" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    @pytest.mark.parametrize("ext", [".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv", ".webm"])
    def test_process_video_accepts_valid_extensions(self, ext):
        """
        Verify that process_video accepts all valid video extensions.

        Each supported video format should be accepted by the validation
        logic (though processing will fail without actual video content).

        Parameters
        ----------
        ext : str
            The video file extension to test.

        Returns
        -------
        None
            Test passes if extension validation succeeds.
        """
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
            temp_path = f.name

        try:
            transcriber = AudioTranscriber(
                hf_token="hf_validtokenexampletest123456789",
                whisper_model="base",
                use_progress_bars=False
            )
            # Patch the audio extraction to avoid needing real video
            with patch.object(transcriber, 'extract_audio') as mock_extract:
                with patch.object(transcriber, 'process_audio') as mock_process:
                    mock_extract.return_value = ("test.mp3", "test.wav")
                    mock_process.return_value = {"csv_file": "test.csv", "txt_file": "test.txt"}

                    # Should not raise ValueError for extension
                    # Will use mocked methods
                    result = transcriber.process_video(temp_path)
                    assert "mp3_file" in result or mock_process.called
        finally:
            os.unlink(temp_path)


# ========================================== PROCESS AUDIO =============================================

class TestProcessAudio:
    """
    Test suite for the process_audio method.

    This class contains tests for the AudioTranscriber.process_audio method,
    which handles the diarization and transcription pipeline for audio files.
    The tests use mocking to avoid requiring actual audio processing.

    The tests verify correct file validation, format checking, and proper
    handling of output paths.
    """

    def test_process_audio_file_not_found(self):
        """
        Verify that process_audio raises FileNotFoundError for missing files.

        When the specified audio file does not exist, the method should
        raise a FileNotFoundError with a descriptive message.

        Returns
        -------
        None
            Test passes if FileNotFoundError is raised.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model="base"
        )
        with pytest.raises(FileNotFoundError) as exc_info:
            transcriber.process_audio("/nonexistent/path/audio.wav")
        assert "not found" in str(exc_info.value).lower()

    def test_process_audio_invalid_extension(self):
        """
        Verify that process_audio raises ValueError for unsupported formats.

        When provided with a file that has an unsupported audio extension,
        the method should raise a ValueError listing supported formats.

        Returns
        -------
        None
            Test passes if ValueError is raised for invalid extension.
        """
        with tempfile.NamedTemporaryFile(suffix='.xyz', delete=False) as f:
            temp_path = f.name

        try:
            transcriber = AudioTranscriber(
                hf_token="hf_validtokenexampletest123456789",
                whisper_model="base"
            )
            with pytest.raises(ValueError) as exc_info:
                transcriber.process_audio(temp_path)
            assert "Unsupported audio format" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    @pytest.mark.parametrize("ext", [".wav", ".mp3", ".ogg", ".flac", ".m4a"])
    def test_process_audio_accepts_valid_extensions(self, ext):
        """
        Verify that process_audio accepts all valid audio extensions.

        Each supported audio format should be accepted by the validation
        logic (though processing will fail without actual audio content).

        Parameters
        ----------
        ext : str
            The audio file extension to test.

        Returns
        -------
        None
            Test passes if extension validation succeeds.
        """
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
            temp_path = f.name

        try:
            transcriber = AudioTranscriber(
                hf_token="hf_validtokenexampletest123456789",
                whisper_model="base",
                use_progress_bars=False
            )
            # Patch diarization and transcription methods
            with patch.object(transcriber, 'diarize') as mock_diarize:
                with patch.object(transcriber, 'transcribe') as mock_transcribe:
                    mock_diarize.return_value = "test.csv"
                    mock_transcribe.return_value = "test.txt"

                    result = transcriber.process_audio(temp_path)
                    assert "csv_file" in result
                    assert "txt_file" in result
        finally:
            os.unlink(temp_path)


# ========================================== EXTRACT AUDIO =============================================

class TestExtractAudio:
    """
    Test suite for the extract_audio method.

    This class contains tests for the AudioTranscriber.extract_audio method,
    which extracts audio tracks from video files. The tests verify correct
    file validation and proper return value structure.
    """

    def test_extract_audio_file_not_found(self):
        """
        Verify that extract_audio raises FileNotFoundError for missing files.

        When the specified video file does not exist, the method should
        raise a FileNotFoundError with a descriptive message.

        Returns
        -------
        None
            Test passes if FileNotFoundError is raised.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model="base"
        )
        with pytest.raises(FileNotFoundError) as exc_info:
            transcriber.extract_audio("/nonexistent/path/video.mp4")
        assert "not found" in str(exc_info.value).lower()


# ============================================ DIARIZE =================================================

class TestDiarize:
    """
    Test suite for the diarize method.

    This class contains tests for the AudioTranscriber.diarize method,
    which performs speaker diarization on audio files. The tests verify
    correct file validation and CSV output path handling.
    """

    def test_diarize_file_not_found(self):
        """
        Verify that diarize raises FileNotFoundError for missing files.

        When the specified audio file does not exist, the method should
        raise a FileNotFoundError with a descriptive message.

        Returns
        -------
        None
            Test passes if FileNotFoundError is raised.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model="base"
        )
        with pytest.raises(FileNotFoundError) as exc_info:
            transcriber.diarize("/nonexistent/path/audio.wav")
        assert "not found" in str(exc_info.value).lower()


# =========================================== TRANSCRIBE ===============================================

class TestTranscribe:
    """
    Test suite for the transcribe method.

    This class contains tests for the AudioTranscriber.transcribe method,
    which performs speech-to-text transcription with speaker assignment.
    The tests verify file validation for both audio and CSV inputs.
    """

    def test_transcribe_audio_not_found(self):
        """
        Verify that transcribe raises FileNotFoundError for missing audio.

        When the specified audio file does not exist, the method should
        raise a FileNotFoundError with a descriptive message.

        Returns
        -------
        None
            Test passes if FileNotFoundError is raised.
        """
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model="base"
        )
        with pytest.raises(FileNotFoundError) as exc_info:
            transcriber.transcribe("/nonexistent/audio.wav", "/some/path.csv")
        assert "Audio file not found" in str(exc_info.value)

    def test_transcribe_csv_not_found(self):
        """
        Verify that transcribe raises FileNotFoundError for missing CSV.

        When the specified diarization CSV file does not exist, the method
        should raise a FileNotFoundError with a descriptive message.

        Returns
        -------
        None
            Test passes if FileNotFoundError is raised for CSV.
        """
        # Create temporary audio file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_audio = f.name

        try:
            transcriber = AudioTranscriber(
                hf_token="hf_validtokenexampletest123456789",
                whisper_model="base"
            )
            with pytest.raises(FileNotFoundError) as exc_info:
                transcriber.transcribe(temp_audio, "/nonexistent/diarization.csv")
            assert "CSV not found" in str(exc_info.value)
        finally:
            os.unlink(temp_audio)


# =========================================== LOGGER HELPER ============================================

class TestLogFunction:
    """
    Test suite for the module-level _log function.

    This class contains tests for the _log helper function that provides
    unified logging capability for both callback-based and stdout logging.
    """

    def test_log_with_callback(self):
        """
        Verify that _log sends messages to the provided callback.

        When a callback function is provided, the _log function should
        invoke it with the message instead of printing to stdout.

        Returns
        -------
        None
            Test passes if callback receives the message.
        """
        messages = []
        callback = lambda msg: messages.append(msg)
        _log("Test message", callback)
        assert len(messages) == 1
        assert messages[0] == "Test message"

    def test_log_without_callback(self, capsys):
        """
        Verify that _log prints to stdout when no callback is provided.

        When logger_callback is None, the function should fall back to
        printing the message to standard output.

        Parameters
        ----------
        capsys : pytest fixture
            Pytest fixture for capturing stdout/stderr.

        Returns
        -------
        None
            Test passes if message appears in stdout.
        """
        _log("Test stdout message", None)
        captured = capsys.readouterr()
        assert "Test stdout message" in captured.out


# ======================================= INTEGRATION SCENARIOS =========================================

class TestIntegrationScenarios:
    """
    Integration test scenarios for AudioTranscriber.

    This class contains tests that verify the interaction between multiple
    methods and the overall behavior of the AudioTranscriber class in
    realistic usage scenarios.
    """

    def test_transcriber_stores_all_configuration(self):
        """
        Verify that all configuration is properly stored during initialization.

        All parameters passed to the constructor should be accessible as
        instance attributes for use during processing.

        Returns
        -------
        None
            Test passes if all configuration is stored correctly.
        """
        callback = MagicMock()
        transcriber = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model="medium",
            use_progress_bars=False,
            logger_callback=callback
        )

        assert transcriber.hf_token == "hf_validtokenexampletest123456789"
        assert transcriber.whisper_model == "medium"
        assert transcriber.use_progress_bars is False
        assert transcriber.logger_callback == callback

    def test_transcriber_multiple_instances_independent(self):
        """
        Verify that multiple AudioTranscriber instances are independent.

        Each instance should maintain its own configuration without
        affecting other instances.

        Returns
        -------
        None
            Test passes if instances are independent.
        """
        transcriber1 = AudioTranscriber(
            hf_token="hf_validtokenexampletest123456789",
            whisper_model="tiny"
        )
        transcriber2 = AudioTranscriber(
            hf_token="hf_anothertokenexample123456789",
            whisper_model="large"
        )

        assert transcriber1.whisper_model == "tiny"
        assert transcriber2.whisper_model == "large"
        assert transcriber1.hf_token != transcriber2.hf_token


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
