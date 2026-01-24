#!/usr/bin/env python
# coding: utf-8

# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : conftest.py
# Project      : Audio-to-Minutes
# Module       : Pytest Configuration and Shared Fixtures
# Location     : tests/conftest.py
# Create Date  : 2026-01-16
# Description  :
#     Pytest configuration file containing shared fixtures and test setup
#     for the Audio-to-Minutes test suite.
#
#     This module provides:
#       - Shared test fixtures for common test resources
#       - Sample data generators for testing
#       - Mock objects for external dependencies
#       - Temporary file and directory management
#       - Test configuration and markers
#
#     The fixtures in this file are automatically available to all test
#     modules in the tests/ directory without explicit imports.
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-16   :
#              Initial version. Created shared fixtures for temporary files,
#              sample tokens, SRT content, and mock dependencies.
# ==========================================================================================

"""
Pytest Configuration and Shared Fixtures for Audio-to-Minutes Tests.

This module provides pytest configuration and shared fixtures that are
automatically available to all test modules in the tests/ directory.

The fixtures handle common test requirements such as:

- Temporary file and directory creation
- Sample data generation (tokens, SRT files, transcripts)
- Mock objects for external dependencies
- Flask test client configuration
- Logging capture and verification

Usage
-----
Fixtures defined in this file are automatically available to all test
functions. Simply include the fixture name as a parameter::

    def test_example(temp_audio_file, sample_hf_token):
        # temp_audio_file and sample_hf_token are automatically injected
        pass

Fixture Scopes
--------------
- **function**: Created for each test function (default)
- **class**: Created once per test class
- **module**: Created once per test module
- **session**: Created once per test session

Most fixtures use function scope to ensure test isolation. Session-scoped
fixtures are used for expensive setup that can be safely shared.
"""

import os
import sys
import pytest
import tempfile
import shutil
from unittest.mock import MagicMock, patch

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ========================================== SAMPLE TOKENS =============================================

@pytest.fixture
def sample_hf_token():
    """
    Provide a sample valid Hugging Face token for testing.

    This fixture returns a properly formatted Hugging Face token that
    passes validation checks. It is not a real token and should only
    be used for testing purposes.

    Returns
    -------
    str
        A sample Hugging Face token string starting with 'hf_'.
    """
    return "hf_validtokenexampletest123456789012345"


@pytest.fixture
def sample_ollama_token():
    """
    Provide a sample valid Ollama token for testing.

    This fixture returns a token string that meets the minimum length
    requirements for Ollama token validation.

    Returns
    -------
    str
        A sample Ollama token string.
    """
    return "ollama_test_token_12345678901234567890"


@pytest.fixture
def invalid_hf_token():
    """
    Provide an invalid Hugging Face token for testing error handling.

    This fixture returns a token that will fail validation due to
    missing the 'hf_' prefix.

    Returns
    -------
    str
        An invalid token string without proper prefix.
    """
    return "invalid_token_without_prefix"


# ========================================= TEMPORARY FILES ============================================

@pytest.fixture
def temp_directory():
    """
    Create a temporary directory for test files.

    This fixture creates a temporary directory that is automatically
    cleaned up after the test completes. Use this for tests that need
    to create multiple files.

    Yields
    ------
    str
        Path to the temporary directory.
    """
    temp_dir = tempfile.mkdtemp(prefix="atm_test_")
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def temp_text_file(temp_directory):
    """
    Create a temporary text file with sample content.

    This fixture creates a text file in the temporary directory with
    some sample content for testing file operations.

    Parameters
    ----------
    temp_directory : str
        Path to the temporary directory (injected fixture).

    Yields
    ------
    str
        Path to the temporary text file.
    """
    file_path = os.path.join(temp_directory, "test_file.txt")
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write("Sample text content for testing.\n")
        f.write("Line with  double  spaces  for  testing.\n")
    yield file_path


@pytest.fixture
def temp_srt_file(temp_directory):
    """
    Create a temporary SRT subtitle file with sample content.

    This fixture creates a valid SRT file with multiple subtitle blocks
    for testing subtitle parsing and processing functions.

    Parameters
    ----------
    temp_directory : str
        Path to the temporary directory (injected fixture).

    Yields
    ------
    str
        Path to the temporary SRT file.
    """
    file_path = os.path.join(temp_directory, "test_subtitles.srt")
    content = """1
00:00:01,000 --> 00:00:04,000
First subtitle block.

2
00:00:05,500 --> 00:00:09,000
Second subtitle block
with multiple lines.

3
00:00:10,000 --> 00:00:15,500
Third subtitle block.
"""
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    yield file_path


@pytest.fixture
def temp_csv_file(temp_directory):
    """
    Create a temporary CSV file mimicking diarization output.

    This fixture creates a CSV file with speaker diarization data
    for testing transcription functions that require diarization input.

    Parameters
    ----------
    temp_directory : str
        Path to the temporary directory (injected fixture).

    Yields
    ------
    str
        Path to the temporary CSV file.
    """
    file_path = os.path.join(temp_directory, "diarization.csv")
    content = """start,end,speaker
0.0,5.5,SPEAKER_00
5.5,12.3,SPEAKER_01
12.3,18.7,SPEAKER_00
18.7,25.0,SPEAKER_02
"""
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    yield file_path


# ========================================== MOCK OBJECTS ==============================================

@pytest.fixture
def mock_audio_transcriber():
    """
    Create a mock AudioTranscriber instance.

    This fixture provides a MagicMock that mimics the AudioTranscriber
    class, allowing tests to verify method calls without requiring
    heavy ML dependencies.

    Returns
    -------
    MagicMock
        A mock AudioTranscriber instance.
    """
    mock = MagicMock()
    mock.process_video.return_value = {
        'mp3_file': '/path/to/output.mp3',
        'wav_file': '/path/to/output.wav',
        'csv_file': '/path/to/output.csv',
        'txt_file': '/path/to/output.txt'
    }
    mock.process_audio.return_value = {
        'csv_file': '/path/to/output.csv',
        'txt_file': '/path/to/output.txt'
    }
    mock.extract_audio.return_value = ('/path/to/output.mp3', '/path/to/output.wav')
    mock.diarize.return_value = '/path/to/output.csv'
    mock.transcribe.return_value = '/path/to/output.txt'
    return mock


@pytest.fixture
def mock_logger_callback():
    """
    Create a mock logger callback that captures messages.

    This fixture provides a callback function that stores all messages
    passed to it, allowing tests to verify logging behavior.

    Returns
    -------
    tuple
        A tuple of (callback_function, messages_list) where messages_list
        contains all messages passed to the callback.
    """
    messages = []
    callback = lambda msg: messages.append(msg)
    return callback, messages


# ======================================== SAMPLE DATA =================================================

@pytest.fixture
def sample_subtitle_block():
    """
    Provide a sample subtitle block dictionary.

    This fixture returns a dictionary representing a single SRT subtitle
    block with all required fields for testing subtitle processing.

    Returns
    -------
    dict
        A subtitle block with 'number', 'start', 'end', and 'text' keys.
    """
    return {
        'number': 1,
        'start': '00:00:01,000',
        'end': '00:00:05,000',
        'text': 'Sample subtitle text for testing purposes.'
    }


@pytest.fixture
def sample_long_subtitle_block():
    """
    Provide a sample long subtitle block that requires splitting.

    This fixture returns a subtitle block with text that exceeds the
    maximum character limit and should be split by processing functions.

    Returns
    -------
    dict
        A subtitle block with long text that needs splitting.
    """
    long_text = "This is a very long subtitle text that should definitely " \
                "be split into multiple blocks because it exceeds the maximum " \
                "allowed characters per subtitle block and would not be readable " \
                "if displayed all at once on screen."
    return {
        'number': 1,
        'start': '00:00:01,000',
        'end': '00:00:30,000',
        'text': long_text
    }


@pytest.fixture
def sample_transcript_content():
    """
    Provide sample transcript content for testing.

    This fixture returns a multi-line string representing a typical
    speaker-labeled transcript output.

    Returns
    -------
    str
        Sample transcript content with timestamps and speaker labels.
    """
    return """[0:00:01.500 --> 0:00:05.200] SPEAKER_00: Hello everyone, welcome to the meeting.
[0:00:05.500 --> 0:00:12.300] SPEAKER_01: Thanks for having us. Let's discuss the agenda.
[0:00:12.500 --> 0:00:18.700] SPEAKER_00: Sure, first item is the project update.
[0:00:19.000 --> 0:00:25.000] SPEAKER_02: I have some updates on that topic.
"""


# ========================================= FLASK FIXTURES =============================================

@pytest.fixture
def flask_app():
    """
    Create a Flask application configured for testing.

    This fixture imports and configures the Flask app from the main
    application module with testing settings.

    Yields
    ------
    Flask
        The configured Flask application instance.
    """
    from app import app
    app.config['TESTING'] = True
    app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()
    yield app
    # Cleanup
    if os.path.exists(app.config['UPLOAD_FOLDER']):
        shutil.rmtree(app.config['UPLOAD_FOLDER'], ignore_errors=True)


@pytest.fixture
def flask_client(flask_app):
    """
    Create a Flask test client for making requests.

    This fixture provides a test client that can be used to make
    HTTP requests to the Flask application.

    Parameters
    ----------
    flask_app : Flask
        The Flask application instance (injected fixture).

    Yields
    ------
    FlaskClient
        A Flask test client instance.
    """
    with flask_app.test_client() as client:
        yield client


# ======================================= PYTEST CONFIGURATION =========================================

def pytest_configure(config):
    """
    Configure pytest with custom markers.

    This hook is called early during pytest initialization to register
    custom markers used in the test suite.

    Parameters
    ----------
    config : pytest.Config
        The pytest configuration object.
    """
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "requires_gpu: marks tests that require GPU access"
    )
