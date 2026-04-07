#!/usr/bin/env python
# coding: utf-8
# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : cli.py
# Project      : Audio-to-Minutes
# Module       : Command-Line Interface Entry Point
# Description  :
#     Thin CLI entry point for the Audio-to-Minutes pipeline.
#     Delegates all processing to the core engine (Audio_To_Minutes.py).
#
#     Usage:
#       python cli.py video.mp4
#       python cli.py audio.wav --whisper-model medium --token hf_xxx
# ==========================================================================================

"""
Audio-to-Minutes CLI entry point.

Run the full transcription pipeline from the command line.
For library usage, import AudioTranscriber from AudioTranscript instead.
"""

from src.transcription.engine import cli_main, running_in_jupyter

if __name__ == "__main__" and not running_in_jupyter():
    cli_main()
