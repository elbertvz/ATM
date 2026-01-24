#!/usr/bin/env python
# coding: utf-8

# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : __init__.py
# Project      : Audio-to-Minutes
# Module       : Test Package Initializer
# Location     : tests/__init__.py
# Create Date  : 2026-01-16
# Description  :
#     Package initializer for the Audio-to-Minutes test suite.
#
#     This module marks the tests directory as a Python package, enabling
#     proper imports and test discovery by pytest and other testing frameworks.
#
#     The test suite provides comprehensive unit tests for all modules in the
#     Audio-to-Minutes application:
#       - test_audio_to_minutes.py : Core transcription and diarization engine
#       - test_audio_transcript.py : AudioTranscriber OOP API
#       - test_flask_processor.py  : Flask integration adapter
#       - test_app.py              : Flask web application routes
#       - test_atm_gui.py          : Tkinter GUI controller functions
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-16   :
#              Initial version. Created test package structure with
#              comprehensive coverage for all application modules.
# ==========================================================================================

"""
Audio-to-Minutes Test Suite Package.

This package contains comprehensive unit tests for the Audio-to-Minutes
application, covering all major modules and their functionality.

Package Structure
-----------------
The test suite is organized to mirror the application's module structure:

- **test_audio_to_minutes.py**
  Tests for the core transcription and diarization engine, including
  timestamp utilities, SRT processing, and text cleaning functions.

- **test_audio_transcript.py**
  Tests for the AudioTranscriber class, which provides the object-oriented
  API for audio/video processing.

- **test_flask_processor.py**
  Tests for the FlaskAudioProcessor adapter that bridges the core engine
  with the Flask web application.

- **test_app.py**
  Tests for Flask route handlers and helper functions in the web interface.

- **test_atm_gui.py**
  Tests for Tkinter GUI support functions including token management,
  validation, and logging utilities.

Running the Tests
-----------------
Run all tests using pytest::

    pytest tests/ -v

Run tests for a specific module::

    pytest tests/test_audio_to_minutes.py -v

Run with coverage report::

    pytest tests/ --cov=. --cov-report=html

Test Dependencies
-----------------
The test suite requires the following dependencies:

- pytest
- pytest-cov (optional, for coverage reports)
- unittest.mock (included in Python standard library)

All heavy application dependencies (Whisper, PyAnnote, MoviePy) are mocked
in the tests to ensure fast, isolated unit tests that do not require
GPU access or network connectivity.
"""
