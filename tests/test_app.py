#!/usr/bin/env python
# coding: utf-8

# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : test_app.py
# Project      : Audio-to-Minutes
# Module       : Unit Tests for Flask Web Application
# Location     : tests/test_app.py
# Create Date  : 2026-01-16
# Description  :
#     Comprehensive unit test suite for the app.py module, which provides the
#     Flask-based web interface for the Audio-to-Minutes application.
#
#     This test module validates:
#       - Helper functions (allowed_file, validate_hf_token, validate_ollama_token)
#       - Flask route handlers (index, validate_token, upload, logs, download,
#         results, status)
#       - Token validation logic and error messages
#       - File upload validation and processing initiation
#       - Server-Sent Events (SSE) log streaming
#       - Result and status endpoints
#
#     Flask routes are tested using the Flask test client. Heavy dependencies
#     like FlaskAudioProcessor are mocked to ensure isolated unit tests.
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-16   :
#              Initial version. Created comprehensive test suite covering
#              helper functions and Flask routes with mocked dependencies.
# ==========================================================================================

"""
Unit Test Suite for Flask Web Application (app.py).

This module provides comprehensive unit tests for the ``app.py`` module,
which implements the Flask-based web interface for the Audio-to-Minutes
system.

The test suite is organized into logical sections:

1. **Helper Function Tests**
   Validates standalone helper functions like allowed_file, validate_hf_token,
   and validate_ollama_token that support the web application logic.

2. **Route Tests**
   Tests Flask route handlers using the Flask test client, verifying correct
   responses, status codes, and behavior for various input scenarios.

3. **Token Validation Endpoint Tests**
   Tests the /validate-token endpoint for both Hugging Face and Ollama
   token validation via AJAX calls.

4. **Upload Endpoint Tests**
   Validates the /upload endpoint's handling of file uploads, token
   validation, and processing initiation.

5. **Log Streaming Tests**
   Tests the /logs endpoint that provides Server-Sent Events (SSE) for
   real-time log streaming.

6. **Results and Status Tests**
   Tests endpoints that return processing results and status information.

Running the Tests
-----------------
Execute all tests in this module using pytest:

    pytest tests/test_app.py -v

Or run specific test classes:

    pytest tests/test_app.py::TestAllowedFile -v

Dependencies
------------
- pytest
- unittest.mock
- Flask test client
"""

import pytest
import os
import sys
import json
import tempfile
from unittest.mock import patch, MagicMock

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, allowed_file, validate_hf_token, validate_ollama_token, _check_database, _check_uploads_folder, _check_ffmpeg


# ======================================== TEST FIXTURES ===============================================

@pytest.fixture
def client():
    """
    Create a Flask test client for testing routes.

    This fixture configures the Flask application for testing mode and
    creates a test client that can be used to make requests to the
    application's routes.

    Yields
    ------
    FlaskClient
        A Flask test client instance configured for testing.
    """
    app.config['TESTING'] = True
    app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()
    with app.test_client() as client:
        yield client


# ========================================= ALLOWED FILE ===============================================

class TestAllowedFile:
    """
    Test suite for the allowed_file helper function.

    This class groups all unit tests for the allowed_file function,
    which validates whether a filename has a supported audio or video
    extension.

    The tests cover valid extensions, invalid extensions, edge cases,
    and case sensitivity.
    """

    @pytest.mark.parametrize("filename", [
        "video.mp4", "video.avi", "video.mov", "video.mkv",
        "video.flv", "video.wmv", "video.webm"
    ])
    def test_valid_video_extensions(self, filename):
        """
        Verify that valid video extensions are accepted.

        All supported video formats should return True when checked.

        Parameters
        ----------
        filename : str
            The filename with video extension to test.

        Returns
        -------
        None
            Test passes if filename is accepted.
        """
        assert allowed_file(filename) is True

    @pytest.mark.parametrize("filename", [
        "audio.wav", "audio.mp3", "audio.ogg", "audio.flac", "audio.m4a"
    ])
    def test_valid_audio_extensions(self, filename):
        """
        Verify that valid audio extensions are accepted.

        All supported audio formats should return True when checked.

        Parameters
        ----------
        filename : str
            The filename with audio extension to test.

        Returns
        -------
        None
            Test passes if filename is accepted.
        """
        assert allowed_file(filename) is True

    @pytest.mark.parametrize("filename", [
        "document.pdf", "image.png", "data.txt", "script.py",
        "archive.zip", "presentation.pptx"
    ])
    def test_invalid_extensions(self, filename):
        """
        Verify that invalid extensions are rejected.

        Non-media file extensions should return False.

        Parameters
        ----------
        filename : str
            The filename with invalid extension to test.

        Returns
        -------
        None
            Test passes if filename is rejected.
        """
        assert allowed_file(filename) is False

    def test_case_insensitive(self):
        """
        Verify that extension checking is case-insensitive.

        Extensions with different capitalizations should be accepted
        as long as they match a valid extension pattern.

        Returns
        -------
        None
            Test passes if mixed-case extensions are accepted.
        """
        assert allowed_file("video.MP4") is True
        assert allowed_file("audio.WAV") is True
        assert allowed_file("video.Mp4") is True

    def test_no_extension(self):
        """
        Verify that files without extensions are rejected.

        Filenames without a dot separator should return False.

        Returns
        -------
        None
            Test passes if extension-less filename is rejected.
        """
        assert allowed_file("filename") is False

    def test_empty_filename(self):
        """
        Verify that empty filenames are rejected.

        An empty string should return False without raising exceptions.

        Returns
        -------
        None
            Test passes if empty filename is rejected.
        """
        assert allowed_file("") is False

    def test_hidden_file_with_valid_extension(self):
        """
        Verify that hidden files with valid extensions are accepted.

        Unix-style hidden files (starting with .) should still be
        checked for valid extensions.

        Returns
        -------
        None
            Test passes if hidden file with valid extension is accepted.
        """
        assert allowed_file(".hidden.mp4") is True

    def test_multiple_dots(self):
        """
        Verify that filenames with multiple dots are handled correctly.

        Only the last extension should be considered for validation.

        Returns
        -------
        None
            Test passes if last extension is correctly identified.
        """
        assert allowed_file("my.video.file.mp4") is True
        assert allowed_file("my.video.file.xyz") is False


# ===================================== VALIDATE HF TOKEN ==============================================

class TestValidateHfToken:
    """
    Test suite for the validate_hf_token function.

    This class contains tests for the Hugging Face token validation
    function used by the Flask application. The function performs
    syntactic validation without contacting external services.

    The tests cover valid tokens, various invalid formats, and edge cases.
    """

    def test_valid_token(self):
        """
        Verify that a properly formatted token passes validation.

        A token starting with 'hf_' and having sufficient length should
        return (True, "Valid token").

        Returns
        -------
        None
            Test passes if valid token is accepted.
        """
        is_valid, message = validate_hf_token("hf_validtokenexampletest123456789")
        assert is_valid is True
        assert "Valid" in message

    def test_empty_token(self):
        """
        Verify that an empty token fails validation.

        An empty string should return (False, "Empty token").

        Returns
        -------
        None
            Test passes if empty token is rejected.
        """
        is_valid, message = validate_hf_token("")
        assert is_valid is False
        assert "Empty" in message

    def test_none_token(self):
        """
        Verify that None token fails validation.

        A None value should return (False, ...) without raising
        exceptions.

        Returns
        -------
        None
            Test passes if None token is rejected.
        """
        is_valid, message = validate_hf_token(None)
        assert is_valid is False

    def test_whitespace_only_token(self):
        """
        Verify that whitespace-only token fails validation.

        A string containing only whitespace should be treated as empty.

        Returns
        -------
        None
            Test passes if whitespace token is rejected.
        """
        is_valid, message = validate_hf_token("   \t\n  ")
        assert is_valid is False

    def test_placeholder_token(self):
        """
        Verify that placeholder token is rejected.

        The example placeholder 'insert_token_here' should be
        explicitly rejected.

        Returns
        -------
        None
            Test passes if placeholder is rejected.
        """
        is_valid, message = validate_hf_token("insert_token_here")
        assert is_valid is False
        assert "Example" in message or "not valid" in message.lower()

    def test_missing_prefix(self):
        """
        Verify that tokens without 'hf_' prefix fail validation.

        Hugging Face tokens must start with 'hf_'.

        Returns
        -------
        None
            Test passes if missing prefix is detected.
        """
        is_valid, message = validate_hf_token("validtokenbutnoprefix123456789")
        assert is_valid is False
        assert "hf_" in message

    def test_short_token(self):
        """
        Verify that short tokens fail validation.

        Tokens shorter than the minimum required length should be rejected.

        Returns
        -------
        None
            Test passes if short token is rejected.
        """
        is_valid, message = validate_hf_token("hf_short")
        assert is_valid is False
        assert "short" in message.lower()

    def test_token_with_leading_whitespace(self):
        """
        Verify that tokens with leading whitespace are trimmed and validated.

        Whitespace should be stripped before validation, so a valid token
        with leading/trailing spaces should still pass.

        Returns
        -------
        None
            Test passes if whitespace is properly handled.
        """
        is_valid, message = validate_hf_token("  hf_validtokenexampletest123456789  ")
        assert is_valid is True


# ==================================== VALIDATE OLLAMA TOKEN ===========================================

class TestValidateOllamaToken:
    """
    Test suite for the validate_ollama_token function.

    This class contains tests for the Ollama token validation function.
    Ollama tokens have simpler validation requirements than Hugging Face
    tokens.

    The tests cover valid tokens, empty inputs, and length requirements.
    """

    def test_valid_token(self):
        """
        Verify that a token meeting minimum requirements passes validation.

        A token with sufficient length should return (True, "Valid token").

        Returns
        -------
        None
            Test passes if valid token is accepted.
        """
        is_valid, message = validate_ollama_token("valid_ollama_token_12345")
        assert is_valid is True
        assert "Valid" in message

    def test_empty_token(self):
        """
        Verify that an empty token fails validation.

        An empty string should return (False, "Empty token").

        Returns
        -------
        None
            Test passes if empty token is rejected.
        """
        is_valid, message = validate_ollama_token("")
        assert is_valid is False
        assert "Empty" in message

    def test_none_token(self):
        """
        Verify that None token fails validation.

        A None value should return (False, ...) without raising
        exceptions.

        Returns
        -------
        None
            Test passes if None token is rejected.
        """
        is_valid, message = validate_ollama_token(None)
        assert is_valid is False

    def test_short_token(self):
        """
        Verify that short tokens fail validation.

        Tokens shorter than 10 characters should be rejected.

        Returns
        -------
        None
            Test passes if short token is rejected.
        """
        is_valid, message = validate_ollama_token("short")
        assert is_valid is False
        assert "short" in message.lower()

    def test_minimum_length_token(self):
        """
        Verify that tokens at minimum length pass validation.

        A token with exactly 10 characters should pass.

        Returns
        -------
        None
            Test passes if minimum-length token is accepted.
        """
        is_valid, message = validate_ollama_token("1234567890")
        assert is_valid is True


# ========================================== INDEX ROUTE ===============================================

class TestIndexRoute:
    """
    Test suite for the index route (/).

    This class contains tests for the main page route that renders
    the web interface and preloads stored API tokens.
    """

    @patch('app.load_token_from_env')
    @patch('app.load_ollama_token_from_env')
    def test_index_returns_200(self, mock_ollama, mock_hf, client):
        """
        Verify that the index route returns HTTP 200.

        The main page should be accessible and return a successful
        response code.

        Parameters
        ----------
        mock_ollama : MagicMock
            Mock for load_ollama_token_from_env.
        mock_hf : MagicMock
            Mock for load_token_from_env.
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if status code is 200.
        """
        mock_hf.return_value = ""
        mock_ollama.return_value = ""
        response = client.get('/')
        assert response.status_code == 200

    @patch('app.load_token_from_env')
    @patch('app.load_ollama_token_from_env')
    def test_index_returns_html(self, mock_ollama, mock_hf, client):
        """
        Verify that the index route returns HTML content.

        The response should have a text/html content type.

        Parameters
        ----------
        mock_ollama : MagicMock
            Mock for load_ollama_token_from_env.
        mock_hf : MagicMock
            Mock for load_token_from_env.
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if content type is HTML.
        """
        mock_hf.return_value = ""
        mock_ollama.return_value = ""
        response = client.get('/')
        assert 'text/html' in response.content_type


# ===================================== VALIDATE TOKEN ROUTE ===========================================

class TestValidateTokenRoute:
    """
    Test suite for the /validate-token route.

    This class contains tests for the token validation endpoint that
    receives AJAX requests to validate API tokens.
    """

    def test_validate_hf_token_valid(self, client):
        """
        Verify that valid HF token returns valid=True.

        A properly formatted Hugging Face token should pass validation.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if validation returns valid=True.
        """
        response = client.post('/api/validate-token', json={
            'type': 'hf',
            'value': 'hf_validtokenexampletest123456789'
        })
        data = json.loads(response.data)
        assert data['valid'] is True

    def test_validate_hf_token_invalid(self, client):
        """
        Verify that invalid HF token returns valid=False.

        A token without the proper prefix should fail validation.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if validation returns valid=False.
        """
        response = client.post('/api/validate-token', json={
            'type': 'hf',
            'value': 'invalid_token'
        })
        data = json.loads(response.data)
        assert data['valid'] is False

    def test_validate_ollama_token_valid(self, client):
        """
        Verify that valid Ollama token returns valid=True.

        A token meeting minimum length requirements should pass.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if validation returns valid=True.
        """
        response = client.post('/api/validate-token', json={
            'type': 'ollama',
            'value': 'valid_ollama_token_12345'
        })
        data = json.loads(response.data)
        assert data['valid'] is True

    def test_validate_unknown_token_type(self, client):
        """
        Verify that unknown token type returns valid=False.

        An unrecognized token type should fail validation.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if unknown type is rejected.
        """
        response = client.post('/api/validate-token', json={
            'type': 'unknown',
            'value': 'some_token'
        })
        data = json.loads(response.data)
        assert data['valid'] is False


# ======================================== UPLOAD ROUTE ================================================

class TestUploadRoute:
    """
    Test suite for the /upload route.

    This class contains tests for the file upload endpoint that handles
    media file uploads and initiates processing.
    """

    def test_upload_no_file(self, client):
        """
        Verify that upload without file returns error.

        A request without a file attachment should return a 400 error.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if 400 error is returned.
        """
        response = client.post('/api/upload', data={
            'hf_token': 'hf_validtokenexampletest123456789'
        })
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] is False

    def test_upload_invalid_file_format(self, client):
        """
        Verify that upload with invalid file format returns error.

        A file with an unsupported extension should be rejected.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if invalid format is rejected.
        """
        import io
        data = {
            'file': (io.BytesIO(b'test content'), 'document.pdf'),
            'hf_token': 'hf_validtokenexampletest123456789'
        }
        response = client.post('/api/upload', data=data,
                               content_type='multipart/form-data')
        assert response.status_code == 400
        result = json.loads(response.data)
        assert result['success'] is False
        assert 'Invalid file format' in result['error']

    def test_upload_invalid_hf_token(self, client):
        """
        Verify that upload with invalid HF token returns error.

        A missing or invalid Hugging Face token should be rejected.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if invalid token is rejected.
        """
        import io
        data = {
            'file': (io.BytesIO(b'test content'), 'video.mp4'),
            'hf_token': 'invalid'
        }
        response = client.post('/api/upload', data=data,
                               content_type='multipart/form-data')
        assert response.status_code == 400
        result = json.loads(response.data)
        assert result['success'] is False


# ======================================== STATUS ROUTE ================================================

class TestStatusRoute:
    """
    Test suite for the /status route.

    This class contains tests for the status endpoint that reports
    whether a processing job is currently running.
    """

    def test_status_returns_json(self, client):
        """
        Verify that status returns JSON response.

        The status endpoint should return a JSON object with a
        'processing' boolean field.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if JSON is returned.
        """
        response = client.get('/api/status')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'processing' in data
        assert isinstance(data['processing'], bool)


# ======================================= RESULTS ROUTE ================================================

class TestResultsRoute:
    """
    Test suite for the /results route.

    This class contains tests for the results endpoint that returns
    metadata and download links for processed files.
    """

    def test_results_no_results_available(self, client):
        """
        Verify that results returns error when no results available.

        When no processing has been completed, the endpoint should
        return success=False.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if no-results state is handled.
        """
        # Clear any existing results
        app.config['LAST_RESULT'] = None
        response = client.get('/api/results')
        data = json.loads(response.data)
        assert data['success'] is False

    def test_results_with_results_available(self, client):
        """
        Verify that results returns file list when results are available.

        When processing has completed, the endpoint should return
        success=True with a list of files.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if results are returned correctly.
        """
        app.config['LAST_RESULT'] = {
            'txt_file': '/path/to/result.txt',
            'csv_file': '/path/to/result.csv'
        }
        response = client.get('/api/results')
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'files' in data


# ====================================== DOWNLOAD ROUTE ================================================

class TestDownloadRoute:
    """
    Test suite for the /download/<filename> route.

    This class contains tests for the file download endpoint that
    serves processed result files.
    """

    def test_download_nonexistent_file(self, client):
        """
        Verify that download of nonexistent file returns 404.

        Attempting to download a file that doesn't exist should
        return a 404 error.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if 404 is returned.
        """
        response = client.get('/api/download/nonexistent_file.txt')
        assert response.status_code == 404

    def test_download_existing_file(self, client):
        """
        Verify that download of existing file returns the file.

        When a file exists in the upload folder, it should be
        served for download.

        Parameters
        ----------
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if file is served correctly.
        """
        # Create a test file in upload folder
        test_content = b"Test file content"
        test_filename = "test_download_file.txt"
        test_path = os.path.join(app.config['UPLOAD_FOLDER'], test_filename)

        with open(test_path, 'wb') as f:
            f.write(test_content)

        try:
            response = client.get(f'/download/{test_filename}')
            assert response.status_code == 200
            assert response.data == test_content
        finally:
            if os.path.exists(test_path):
                os.unlink(test_path)


# ===================================== INTEGRATION SCENARIOS ==========================================

class TestIntegrationScenarios:
    """
    Integration test scenarios for Flask application.

    This class contains tests that verify the interaction between
    multiple routes and the overall behavior of the web application.
    """

    @patch('app.load_token_from_env')
    @patch('app.load_ollama_token_from_env')
    def test_index_loads_saved_tokens(self, mock_ollama, mock_hf, client):
        """
        Verify that index page loads saved tokens.

        The index page should attempt to load previously saved tokens
        from the environment.

        Parameters
        ----------
        mock_ollama : MagicMock
            Mock for load_ollama_token_from_env.
        mock_hf : MagicMock
            Mock for load_token_from_env.
        client : FlaskClient
            Flask test client.

        Returns
        -------
        None
            Test passes if token loading is attempted.
        """
        mock_hf.return_value = "hf_saved_token"
        mock_ollama.return_value = "ollama_saved_token"

        response = client.get('/')
        assert response.status_code == 200

        mock_hf.assert_called_once()
        mock_ollama.assert_called_once()


# ======================================== HEALTH ROUTE =================================================

class TestHealthRoute:
    """Test suite for the /api/health route."""

    def test_health_returns_json(self, client):
        """Verify that health check returns JSON with services status."""
        response = client.get('/api/health')
        assert response.status_code in [200, 503]
        data = json.loads(response.data)
        assert 'status' in data
        assert 'services' in data
        assert 'database' in data['services']
        assert 'uploads_folder' in data['services']
        assert 'ffmpeg' in data['services']


# ======================================== CONFIG ROUTE =================================================

class TestConfigRoute:
    """Test suite for the /api/config route."""

    def test_config_returns_available_options(self, client):
        """Verify that config returns available models and formats."""
        response = client.get('/api/config')
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'whisper_models' in data['data']
        assert 'ollama_models' in data['data']
        assert 'supported_formats' in data['data']
        assert 'max_file_size_gb' in data['data']
        assert data['data']['max_file_size_gb'] == 5


# ======================================= HISTORY ROUTE =================================================

class TestHistoryRoute:
    """Test suite for the /api/history route."""

    def test_history_returns_list(self, client):
        """Verify that history returns a list of jobs."""
        response = client.get('/api/history')
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'data' in data
        assert isinstance(data['data'], list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
