#!/usr/bin/env python
# coding: utf-8

# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : test_flask_processor.py
# Project      : Audio-to-Minutes
# Module       : Unit Tests for flask_processor
# Location     : tests/test_flask_processor.py
# Create Date  : 2026-01-16
# Description  :
#     Comprehensive unit test suite for the flask_processor module, which provides
#     the Flask integration layer for the Audio-to-Minutes processing pipeline.
#
#     This test module validates:
#       - FlaskAudioProcessor class initialization and configuration
#       - Callback-based logging mechanism with timestamp formatting
#       - Video and audio processing method delegation
#       - Error handling and exception propagation
#       - Integration with the underlying AudioTranscriber
#
#     The AudioTranscriber dependency is mocked throughout to ensure isolated
#     unit tests that do not require heavy ML dependencies.
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-16   :
#              Initial version. Created comprehensive test suite covering
#              FlaskAudioProcessor initialization, logging, and processing
#              methods with mocked AudioTranscriber dependency.
# ==========================================================================================

"""
Unit Test Suite for flask_processor Module.

This module provides comprehensive unit tests for the ``flask_processor`` module,
which implements the Flask integration layer for the Audio-to-Minutes system
through the ``FlaskAudioProcessor`` class.

The test suite is organized into logical sections:

1. **Initialization Tests**
   Validates the FlaskAudioProcessor constructor behavior, including proper
   creation of the underlying AudioTranscriber instance with correct
   configuration.

2. **Logging Tests**
   Tests the _log method that provides timestamped logging through callbacks,
   ensuring proper message formatting and callback invocation.

3. **Video Processing Tests**
   Verifies the process_video method correctly delegates to AudioTranscriber
   and handles logging, errors, and return values properly.

4. **Audio Processing Tests**
   Tests the process_audio method for correct delegation, logging, and
   error handling.

5. **Individual Pipeline Stage Tests**
   Tests extract_audio, diarize, and transcribe methods independently.

6. **Error Handling Tests**
   Validates that exceptions from the underlying AudioTranscriber are
   properly logged and re-raised.

Running the Tests
-----------------
Execute all tests in this module using pytest:

    pytest tests/test_flask_processor.py -v

Or run specific test classes:

    pytest tests/test_flask_processor.py::TestFlaskAudioProcessorInit -v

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
from unittest.mock import patch, MagicMock, call
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask_processor import FlaskAudioProcessor


# =================================== FLASKAUDIOPROCESSOR INIT ==========================================

class TestFlaskAudioProcessorInit:
    """
    Test suite for FlaskAudioProcessor class initialization.

    This class groups all unit tests related to the FlaskAudioProcessor
    constructor. The tests verify that the class properly initializes
    the underlying AudioTranscriber with correct configuration.

    All tests mock the AudioTranscriber to avoid requiring actual
    authentication tokens or heavy dependencies.
    """

    @patch('src.api.processor.AudioTranscriber')
    def test_init_creates_transcriber(self, mock_transcriber_class):
        """
        Verify that initialization creates an AudioTranscriber instance.

        The FlaskAudioProcessor should create an AudioTranscriber with the
        provided configuration during initialization.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if AudioTranscriber is instantiated.
        """
        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            whisper_model="base"
        )
        mock_transcriber_class.assert_called_once()

    @patch('src.api.processor.AudioTranscriber')
    def test_init_passes_correct_token(self, mock_transcriber_class):
        """
        Verify that initialization passes the Hugging Face token correctly.

        The token provided to FlaskAudioProcessor should be forwarded
        to the AudioTranscriber constructor.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if token is passed correctly.
        """
        processor = FlaskAudioProcessor(
            hf_token="hf_mytesttoken12345678901234",
            whisper_model="base"
        )
        call_kwargs = mock_transcriber_class.call_args[1]
        assert call_kwargs['hf_token'] == "hf_mytesttoken12345678901234"

    @patch('src.api.processor.AudioTranscriber')
    def test_init_passes_correct_model(self, mock_transcriber_class):
        """
        Verify that initialization passes the Whisper model correctly.

        The model name provided to FlaskAudioProcessor should be forwarded
        to the AudioTranscriber constructor.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if model is passed correctly.
        """
        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            whisper_model="medium"
        )
        call_kwargs = mock_transcriber_class.call_args[1]
        assert call_kwargs['whisper_model'] == "medium"

    @patch('src.api.processor.AudioTranscriber')
    def test_init_disables_progress_bars(self, mock_transcriber_class):
        """
        Verify that progress bars are disabled for web usage.

        The FlaskAudioProcessor should always disable progress bars when
        creating the AudioTranscriber, as progress is handled by the web UI.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if progress bars are disabled.
        """
        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            whisper_model="base"
        )
        call_kwargs = mock_transcriber_class.call_args[1]
        assert call_kwargs['use_progress_bars'] is False

    @patch('src.api.processor.AudioTranscriber')
    def test_init_default_model(self, mock_transcriber_class):
        """
        Verify that default Whisper model is 'base'.

        When no whisper_model is specified, the default value should
        be 'base'.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if default model is 'base'.
        """
        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        call_kwargs = mock_transcriber_class.call_args[1]
        assert call_kwargs['whisper_model'] == "base"

    @patch('src.api.processor.AudioTranscriber')
    def test_init_stores_log_callback(self, mock_transcriber_class):
        """
        Verify that log callback is stored correctly.

        The log_callback provided to FlaskAudioProcessor should be stored
        as an instance attribute for use during logging.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if callback is stored.
        """
        callback = MagicMock()
        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=callback
        )
        assert processor.log_callback == callback

    @patch('src.api.processor.AudioTranscriber')
    def test_init_no_log_callback(self, mock_transcriber_class):
        """
        Verify that log_callback defaults to None when not provided.

        When no log_callback is specified, the attribute should be None.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if callback is None.
        """
        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        assert processor.log_callback is None


# =========================================== LOGGING ==================================================

class TestLogging:
    """
    Test suite for the _log method.

    This class contains tests for the internal _log method that provides
    timestamped logging through callbacks. The method is central to the
    Flask integration as it streams status updates to the web UI.

    The tests verify proper timestamp formatting, callback invocation,
    and handling of messages that already contain timestamps.
    """

    @patch('src.api.processor.AudioTranscriber')
    def test_log_with_callback(self, mock_transcriber_class):
        """
        Verify that _log sends messages to the callback.

        When a log_callback is configured, messages should be routed
        through the callback function.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if callback receives messages.
        """
        messages = []
        callback = lambda msg: messages.append(msg)

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=callback
        )
        processor._log("Test message")

        assert len(messages) == 1
        assert "Test message" in messages[0]

    @patch('src.api.processor.AudioTranscriber')
    def test_log_adds_timestamp(self, mock_transcriber_class):
        """
        Verify that _log adds timestamps to messages.

        Messages without existing timestamps should have a timestamp
        prepended in the format [HH:MM:SS].

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if timestamp is added.
        """
        messages = []
        callback = lambda msg: messages.append(msg)

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=callback
        )
        processor._log("Test message")

        assert messages[0].startswith('[')
        assert ']' in messages[0]

    @patch('src.api.processor.AudioTranscriber')
    def test_log_preserves_existing_timestamp(self, mock_transcriber_class):
        """
        Verify that _log preserves messages that already have timestamps.

        Messages that already start with '[' (indicating an existing
        timestamp) should not have an additional timestamp prepended.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if existing timestamp is preserved.
        """
        messages = []
        callback = lambda msg: messages.append(msg)

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=callback
        )
        processor._log("[12:34:56] Existing timestamp")

        assert messages[0] == "[12:34:56] Existing timestamp"

    @patch('src.api.processor.AudioTranscriber')
    def test_log_without_callback_does_not_crash(self, mock_transcriber_class):
        """
        Verify that _log handles None callback gracefully.

        When no log_callback is configured, the _log method should
        silently skip logging without raising exceptions.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if no exception is raised.
        """
        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=None
        )
        # Should not raise any exception
        processor._log("Test message")


# ======================================== PROCESS VIDEO ===============================================

class TestProcessVideo:
    """
    Test suite for the process_video method.

    This class contains tests for the FlaskAudioProcessor.process_video
    method, which orchestrates video processing and provides logging
    for the web interface.

    The tests verify correct delegation to AudioTranscriber, proper
    logging of progress and results, and error handling.
    """

    @patch('src.api.processor.AudioTranscriber')
    def test_process_video_delegates_to_transcriber(self, mock_transcriber_class):
        """
        Verify that process_video delegates to AudioTranscriber.

        The method should call the transcriber's process_video method
        with the correct arguments.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if delegation occurs correctly.
        """
        mock_transcriber = MagicMock()
        mock_transcriber.process_video.return_value = {
            'mp3_file': 'test.mp3',
            'wav_file': 'test.wav',
            'csv_file': 'test.csv',
            'txt_file': 'test.txt'
        }
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        result = processor.process_video("/path/to/video.mp4")

        mock_transcriber.process_video.assert_called_once()

    @patch('src.api.processor.AudioTranscriber')
    def test_process_video_returns_result(self, mock_transcriber_class):
        """
        Verify that process_video returns the transcriber's result.

        The dictionary returned by the transcriber should be passed
        through to the caller.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if result is returned correctly.
        """
        expected_result = {
            'mp3_file': 'test.mp3',
            'wav_file': 'test.wav',
            'csv_file': 'test.csv',
            'txt_file': 'test.txt'
        }
        mock_transcriber = MagicMock()
        mock_transcriber.process_video.return_value = expected_result
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        result = processor.process_video("/path/to/video.mp4")

        assert result == expected_result

    @patch('src.api.processor.AudioTranscriber')
    def test_process_video_logs_progress(self, mock_transcriber_class):
        """
        Verify that process_video logs progress messages.

        The method should log start, completion, and result information
        through the callback.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if progress is logged.
        """
        messages = []
        callback = lambda msg: messages.append(msg)

        mock_transcriber = MagicMock()
        mock_transcriber.process_video.return_value = {
            'mp3_file': 'test.mp3',
            'wav_file': 'test.wav',
            'csv_file': 'test.csv',
            'txt_file': 'test.txt'
        }
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=callback
        )
        processor.process_video("/path/to/video.mp4")

        assert len(messages) > 0
        assert any("Processing video" in msg for msg in messages)

    @patch('src.api.processor.AudioTranscriber')
    def test_process_video_logs_error_on_exception(self, mock_transcriber_class):
        """
        Verify that process_video logs errors when exceptions occur.

        When the transcriber raises an exception, the error should be
        logged before re-raising.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if error is logged and re-raised.
        """
        messages = []
        callback = lambda msg: messages.append(msg)

        mock_transcriber = MagicMock()
        mock_transcriber.process_video.side_effect = Exception("Processing failed")
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=callback
        )

        with pytest.raises(Exception):
            processor.process_video("/path/to/video.mp4")

        assert any("Error" in msg for msg in messages)


# ======================================== PROCESS AUDIO ===============================================

class TestProcessAudio:
    """
    Test suite for the process_audio method.

    This class contains tests for the FlaskAudioProcessor.process_audio
    method, which handles audio file processing with web-oriented logging.
    """

    @patch('src.api.processor.AudioTranscriber')
    def test_process_audio_delegates_to_transcriber(self, mock_transcriber_class):
        """
        Verify that process_audio delegates to AudioTranscriber.

        The method should call the transcriber's process_audio method
        with the correct arguments.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if delegation occurs correctly.
        """
        mock_transcriber = MagicMock()
        mock_transcriber.process_audio.return_value = {
            'csv_file': 'test.csv',
            'txt_file': 'test.txt'
        }
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        result = processor.process_audio("/path/to/audio.wav")

        mock_transcriber.process_audio.assert_called_once()

    @patch('src.api.processor.AudioTranscriber')
    def test_process_audio_returns_result(self, mock_transcriber_class):
        """
        Verify that process_audio returns the transcriber's result.

        The dictionary returned by the transcriber should be passed
        through to the caller.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if result is returned correctly.
        """
        expected_result = {
            'csv_file': 'test.csv',
            'txt_file': 'test.txt'
        }
        mock_transcriber = MagicMock()
        mock_transcriber.process_audio.return_value = expected_result
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        result = processor.process_audio("/path/to/audio.wav")

        assert result == expected_result


# ======================================== EXTRACT AUDIO ===============================================

class TestExtractAudio:
    """
    Test suite for the extract_audio method.

    This class contains tests for the FlaskAudioProcessor.extract_audio
    method, which extracts audio tracks from video files.
    """

    @patch('src.api.processor.AudioTranscriber')
    def test_extract_audio_delegates_to_transcriber(self, mock_transcriber_class):
        """
        Verify that extract_audio delegates to AudioTranscriber.

        The method should call the transcriber's extract_audio method
        and return the result.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if delegation occurs correctly.
        """
        mock_transcriber = MagicMock()
        mock_transcriber.extract_audio.return_value = ("test.mp3", "test.wav")
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        result = processor.extract_audio("/path/to/video.mp4")

        mock_transcriber.extract_audio.assert_called_once()
        assert result == ("test.mp3", "test.wav")


# =========================================== DIARIZE ==================================================

class TestDiarize:
    """
    Test suite for the diarize method.

    This class contains tests for the FlaskAudioProcessor.diarize method,
    which performs speaker diarization with web-oriented logging.
    """

    @patch('src.api.processor.AudioTranscriber')
    def test_diarize_delegates_to_transcriber(self, mock_transcriber_class):
        """
        Verify that diarize delegates to AudioTranscriber.

        The method should call the transcriber's diarize method
        and return the CSV path.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if delegation occurs correctly.
        """
        mock_transcriber = MagicMock()
        mock_transcriber.diarize.return_value = "test.csv"
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        result = processor.diarize("/path/to/audio.wav")

        mock_transcriber.diarize.assert_called_once()
        assert result == "test.csv"


# ========================================== TRANSCRIBE ================================================

class TestTranscribe:
    """
    Test suite for the transcribe method.

    This class contains tests for the FlaskAudioProcessor.transcribe
    method, which performs speech-to-text transcription with speaker
    assignment.
    """

    @patch('src.api.processor.AudioTranscriber')
    def test_transcribe_delegates_to_transcriber(self, mock_transcriber_class):
        """
        Verify that transcribe delegates to AudioTranscriber.

        The method should call the transcriber's transcribe method
        and return the text file path.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if delegation occurs correctly.
        """
        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = "test.txt"
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345"
        )
        result = processor.transcribe(
            "/path/to/audio.wav",
            "/path/to/diarization.csv"
        )

        mock_transcriber.transcribe.assert_called_once()
        assert result == "test.txt"


# ===================================== INTEGRATION SCENARIOS ==========================================

class TestIntegrationScenarios:
    """
    Integration test scenarios for FlaskAudioProcessor.

    This class contains tests that verify the interaction between multiple
    methods and the overall behavior of the FlaskAudioProcessor in
    realistic web usage scenarios.
    """

    @patch('src.api.processor.AudioTranscriber')
    def test_full_video_processing_logs_all_steps(self, mock_transcriber_class):
        """
        Verify that full video processing logs all steps.

        A complete video processing run should produce log messages for
        each major step and result artifact.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if all steps are logged.
        """
        messages = []
        callback = lambda msg: messages.append(msg)

        mock_transcriber = MagicMock()
        mock_transcriber.process_video.return_value = {
            'mp3_file': '/output/test.mp3',
            'wav_file': '/output/test.wav',
            'csv_file': '/output/test.csv',
            'txt_file': '/output/test.txt'
        }
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=callback
        )
        processor.process_video("/input/video.mp4")

        # Verify multiple log messages were generated
        assert len(messages) >= 2
        # Verify completion messages mention result files
        combined = " ".join(messages)
        assert "MP3" in combined or "mp3" in combined
        assert "TXT" in combined or "txt" in combined or "Transcription" in combined

    @patch('src.api.processor.AudioTranscriber')
    def test_error_handling_preserves_message(self, mock_transcriber_class):
        """
        Verify that error handling preserves error details.

        When an exception occurs, the logged error message should
        contain useful information about what went wrong.

        Parameters
        ----------
        mock_transcriber_class : MagicMock
            Mock for the AudioTranscriber class.

        Returns
        -------
        None
            Test passes if error details are preserved.
        """
        messages = []
        callback = lambda msg: messages.append(msg)

        mock_transcriber = MagicMock()
        mock_transcriber.process_video.side_effect = FileNotFoundError("Video not found")
        mock_transcriber_class.return_value = mock_transcriber

        processor = FlaskAudioProcessor(
            hf_token="hf_testtoken123456789012345",
            log_callback=callback
        )

        with pytest.raises(FileNotFoundError):
            processor.process_video("/nonexistent/video.mp4")

        # Verify error message contains details
        error_messages = [m for m in messages if "Error" in m or "error" in m]
        assert len(error_messages) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
