#!/usr/bin/env python
# coding: utf-8
# %%
# ==========================================================================================
# Author       : Elbert Villarreal (evillarreal@infinite.com)
# Name         : AudioTranscript.py
# DataSet      : Audio / Video files (WAV, MP3, MP4, AVI, MKV, etc.)
# Location     : meeting-minutes-app
# Create date  : 2026-01-14
# Description  :
#     Core transcription engine for Audio-to-Minutes. This module provides both
#     a class-based API (AudioTranscriber) and a CLI entry point to:
#       - Extract audio from video
#       - Perform speaker diarization using pyannote
#       - Transcribe speech using Whisper
#       - Merge diarization + transcription into speaker-labeled text outputs
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-14   : Initial structured header added
#              Formalized module identity for enterprise-grade maintainability
# ==========================================================================================

# %%
"""
AudioTranscript
===============

Core transcription and diarization engine for the Audio-to-Minutes system.

This module provides the full end-to-end pipeline required to transform
audio or video recordings into structured, speaker-labeled transcripts.
It integrates three major processing stages:

1. **Audio extraction**
   Video files are converted into WAV and MP3 audio streams for processing.

2. **Speaker diarization**
   The pyannote.audio library is used to detect who speaks and when,
   producing a time-aligned CSV of speaker segments.

3. **Speech-to-text transcription**
   OpenAI Whisper models are used to transcribe speech, which is then
   merged with diarization results to produce a final, timestamped
   transcript with speaker labels.

The module exposes this functionality through:

- A high-level, object-oriented API via the :class:`AudioTranscriber` class
- A command-line interface (CLI) via the :func:`main` entry point
- Integration hooks for GUI systems via callback-based logging

Design Principles
-----------------
This module follows the principles of the Zen of Python:

- **Explicit is better than implicit**: All processing stages are
  individually defined and validated.
- **Errors should never pass silently**: Invalid files, tokens, and formats
  raise explicit exceptions.
- **Simple is better than complex**: Each step (extract, diarize, transcribe)
  is isolated and testable.
- **Readability counts**: The pipeline is expressed in a linear,
  human-readable workflow.

The code is structured to support:

- CLI usage for batch and automation workflows
- GUI usage with real-time progress reporting
- Unit testing and dependency isolation

Main Components
---------------
AudioTranscriber
    High-level class that orchestrates audio extraction, diarization,
    transcription, and file output management.

main()
    Command-line interface that allows this module to be used directly
    as a processing tool or to launch the GUI frontend.

External Dependencies
---------------------
This module relies on the following key libraries:

- pyannote.audio
- openai-whisper
- ffmpeg (via wrapper functions)
- tqdm (for optional progress bars)

These dependencies are intentionally abstracted behind helper functions
so they can be replaced, mocked, or extended without modifying the core
pipeline.

Intended Audience
-----------------
This module is designed for:

- Data engineers and ML engineers building transcription pipelines
- Analysts generating meeting minutes or interview transcripts
- Developers integrating speech processing into larger applications

It is safe to use both as a library and as a standalone executable.

"""
# %%
# ==================== IMPORTS ====================
# %%
import os
import sys
import time
from typing import Dict, Tuple, Optional, Callable
# %%
# Import all utility functions from Audio_To_Minutes
# This ensures we don't break anything and reuse existing code
from src.transcription.engine import (
    _read_media_duration,
    duration_bar_with_process,
    fecha_actual_formato,
    act_time,
    srt_time_to_timedelta,
    timedelta_to_srt_time,
    split_long_subtitle,
    parse_srt_file,
    process_srt_file,
    extract_audio_from_video,
    _extract_audio_from_video_silent,
    extract_audio_from_video_with_bar,
    diarize_audio_file,
    _diarize_audio_file_silent,
    diarize_audio_file_with_bar,
    definir_hablantes,
    _definir_hablantes_silent,
    definir_hablantes_with_bar,
    limpiar_espacios_dobles,
    MAX_CHARS_PER_LINE,
    MAX_LINES,
    MAX_CHARS_TOTAL,
    CPS
)

# %%
# ========================================== LOGGER HELPER ===========================================
# %%
def _log(message: str, logger_callback: Optional[Callable[[str], None]] = None) -> None:
    """
    Dispatch a log message either to a callback or to standard output.

    This helper provides a unified logging interface for both GUI and
    non-GUI execution modes. When a callback is supplied, the message is
    forwarded to it (typically for display in a GUI log widget). Otherwise,
    the message is printed to standard output.

    Parameters
    ----------
    message : str
        The message to be logged or displayed.
    logger_callback : Callable[[str], None], optional
        A callable that accepts a single string argument. If provided, this
        function will be invoked with ``message`` instead of printing it.

    Returns
    -------
    None
    """
    if logger_callback is not None:
        logger_callback(message)
    else:
        print(message)

# %%
# ===================================== AUDIO TRANSCRIBER CLASS ======================================
# %%
class AudioTranscriber:
    """
    Class for transcribing audio/video files with speaker identification.

    This class encapsulates the entire workflow of:
    1. Extracting audio from video (if needed)
    2. Performing speaker diarization using pyannote.audio
    3. Transcribing audio using Whisper with word-level timestamps
    4. Combining diarization and transcription results

    Attributes:
        hf_token (str): Hugging Face authentication token for pyannote.audio
        whisper_model (str): Whisper model to use (tiny, base, small, medium, large)
        use_progress_bars (bool): Whether to show progress bars during processing

    Example:
        >>> transcriber = AudioTranscriber(hf_token="hf_xxx", whisper_model="base")
        >>> result = transcriber.process_video("meeting.mp4")
        >>> print(f"Transcription saved to: {result['txt_file']}")
    """

    def __init__(
        self,
        hf_token: str,
        whisper_model: str = "base",
        use_progress_bars: bool = True,
        logger_callback: Optional[Callable[[str], None]] = None
    ):
        """
        Initialize an AudioTranscriber instance.

        This constructor validates the Hugging Face authentication token and the
        selected Whisper model before enabling any processing. It also configures
        optional progress reporting and a logging callback, allowing the same
        transcriber to operate in both CLI and GUI contexts.

        Parameters
        ----------
        hf_token : str
            Hugging Face authentication token required for speaker diarization.
            A valid token must be provided and must not be the placeholder value.
            Tokens can be created at https://huggingface.co/settings/tokens
        whisper_model : str, optional
            Whisper model to use for transcription. Must be one of:
            ``"tiny"``, ``"base"``, ``"small"``, ``"medium"``, or ``"large"``.
            The default is ``"base"``, which provides a good balance between
            speed and accuracy.
        use_progress_bars : bool, optional
            If True, progress bars will be displayed during long-running
            operations such as transcription and diarization. Defaults to True.
        logger_callback : Callable[[str], None], optional
            Optional callback used to receive log messages. When provided, all
            informational and status messages will be sent to this callable
            instead of being printed to standard output.

        Raises
        ------
        ValueError
            If ``hf_token`` is missing, empty, or equals the placeholder
            ``"insert_token_here"``.
        ValueError
            If ``whisper_model`` is not one of the supported model names.
        """
        self.hf_token = hf_token
        self.whisper_model = whisper_model
        self.use_progress_bars = use_progress_bars
        self.logger_callback = logger_callback

        # Validate token
        if not self.hf_token or not self.hf_token.strip():
            raise ValueError(
                "Invalid Hugging Face token: token cannot be empty or whitespace."
            )
        self.hf_token = self.hf_token.strip()
        if self.hf_token == "insert_token_here":
            raise ValueError(
                "Invalid Hugging Face token. Please provide a valid token.\n"
                "Get one at: https://huggingface.co/settings/tokens"
            )
        if not self.hf_token.startswith("hf_"):
            raise ValueError(
                "Invalid Hugging Face token: must start with 'hf_'."
            )
        if len(self.hf_token) < 20:
            raise ValueError(
                "Invalid Hugging Face token: token is too short."
            )

        # Validate model
        valid_models = ["tiny", "base", "small", "medium", "large"]
        if self.whisper_model not in valid_models:
            raise ValueError(
                f"Invalid Whisper model '{self.whisper_model}'.\n"
                f"Valid options: {', '.join(valid_models)}"
            )

    def process_video(
        self,
        video_path: str,
        show_output: bool = False,
        output_dir: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Run the complete video-to-transcript processing pipeline.

        This method performs an end-to-end workflow over a video file by executing
        the following stages in order:

        1. Extract audio from the video into both MP3 and WAV formats.
        2. Perform speaker diarization on the WAV audio.
        3. Transcribe the audio using the configured Whisper model.
        4. Merge diarization and transcription results into a speaker-labeled
        transcript.

        The generated artifacts are written to disk and their paths are returned
        in a dictionary for downstream processing.

        Parameters
        ----------
        video_path : str
            Path to the input video file. Supported formats include ``.mp4``,
            ``.avi``, ``.mov``, ``.mkv``, ``.flv``, ``.wmv`` and ``.webm``.
        show_output : bool, optional
            If True, the final transcript will also be printed to standard output.
            Defaults to False.
        output_dir : str, optional
            Directory where output files should be written. If None, files are
            written to the same directory as the input video.

        Returns
        -------
        Dict[str, str]
            Mapping of artifact names to file paths with the following keys:

            - ``"mp3_file"`` : Extracted MP3 audio file.
            - ``"wav_file"`` : Extracted WAV audio file.
            - ``"csv_file"`` : Speaker diarization output (CSV).
            - ``"txt_file"`` : Final transcript with timestamps and speakers.

        Raises
        ------
        FileNotFoundError
            If ``video_path`` does not exist.
        ValueError
            If the file extension is not a supported video format.

        Examples
        --------
        >>> transcriber = AudioTranscriber(hf_token="hf_xxx")
        >>> result = transcriber.process_video("meeting.mp4")
        >>> print(result["txt_file"])
        """
        # Validate file exists
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        # Validate file extension
        file_ext = os.path.splitext(video_path)[1].lower()
        valid_video_exts = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm']
        if file_ext not in valid_video_exts:
            raise ValueError(
                f"Unsupported video format: {file_ext}\n"
                f"Supported formats: {', '.join(valid_video_exts)}"
            )

        _log(f"Processing video: {video_path}", self.logger_callback)

        # Step 1: Extract audio
        if self.use_progress_bars:
            mp3_file, wav_file = extract_audio_from_video_with_bar(video_path, self.logger_callback)
        else:
            mp3_file, wav_file = extract_audio_from_video(video_path, self.logger_callback)

        # Step 2: Process the extracted audio
        result = self.process_audio(wav_file, show_output, output_dir)

        # Add audio files to result
        result['mp3_file'] = mp3_file
        result['wav_file'] = wav_file

        return result

    def process_audio(
        self,
        audio_path: str,
        show_output: bool = False,
        output_dir: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Run the complete audio-to-transcript processing pipeline.

        This method executes the full diarization and transcription workflow
        over an audio file by performing the following steps:

        1. Perform speaker diarization on the input audio.
        2. Transcribe the audio using the configured Whisper model.
        3. Merge diarization and transcription results into a speaker-labeled
        transcript.

        The resulting artifacts are written to disk and their paths are returned
        for downstream processing.

        Parameters
        ----------
        audio_path : str
            Path to the input audio file. Supported formats include ``.wav``,
            ``.mp3``, ``.ogg``, ``.flac`` and ``.m4a``.
        show_output : bool, optional
            If True, the final transcript will also be printed to standard output.
            Defaults to False.
        output_dir : str, optional
            Directory where output files should be written. If None, files are
            written to the same directory as the input audio.

        Returns
        -------
        Dict[str, str]
            Mapping of artifact names to file paths with the following keys:

            - ``"csv_file"`` : Speaker diarization output (CSV).
            - ``"txt_file"`` : Final transcript with timestamps and speakers.

        Raises
        ------
        FileNotFoundError
            If ``audio_path`` does not exist.
        ValueError
            If the file extension is not a supported audio format.

        Examples
        --------
        >>> transcriber = AudioTranscriber(hf_token="hf_xxx")
        >>> result = transcriber.process_audio("audio.wav")
        >>> print(result["txt_file"])
        """
        # Validate file exists
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        # Validate file extension
        file_ext = os.path.splitext(audio_path)[1].lower()
        valid_audio_exts = ['.wav', '.mp3', '.ogg', '.flac', '.m4a']
        if file_ext not in valid_audio_exts:
            raise ValueError(
                f"Unsupported audio format: {file_ext}\n"
                f"Supported formats: {', '.join(valid_audio_exts)}"
            )

        _log(f"Processing audio: {audio_path}", self.logger_callback)

        # Determine output paths
        base_path = audio_path.rsplit('.', 1)[0]
        csv_file = f"{base_path}.csv"
        txt_file = f"{base_path}.txt"

        # If output_dir is specified, adjust paths
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            base_name = os.path.basename(base_path)
            csv_file = os.path.join(output_dir, f"{base_name}.csv")
            txt_file = os.path.join(output_dir, f"{base_name}.txt")

        # Step 1: Diarization
        self.diarize(audio_path, csv_file)

        # Step 2: Transcription
        self.transcribe(audio_path, csv_file, txt_file, show_output)

        return {
            'csv_file': csv_file,
            'txt_file': txt_file
        }

    def extract_audio(self, video_path: str) -> Tuple[str, str]:
        """
        Extract audio tracks from a video file.

        This method converts the audio stream of a video into two formats:
        MP3 for lightweight playback and WAV for high-quality processing
        (used internally for diarization and transcription).

        Parameters
        ----------
        video_path : str
            Path to the input video file.

        Returns
        -------
        Tuple[str, str]
            A tuple ``(mp3_path, wav_path)`` containing the file paths of the
            extracted MP3 and WAV audio files.

        Raises
        ------
        FileNotFoundError
            If ``video_path`` does not exist.

        Examples
        --------
        >>> transcriber = AudioTranscriber(hf_token="hf_xxx")
        >>> mp3_file, wav_file = transcriber.extract_audio("meeting.mp4")
        >>> print(mp3_file, wav_file)
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        if self.use_progress_bars:
            return extract_audio_from_video_with_bar(video_path, self.logger_callback)
        
        return extract_audio_from_video(video_path, self.logger_callback)

    def diarize(self, audio_path: str, csv_output: Optional[str] = None) -> str:
        """
        Perform speaker diarization on an audio file.

        This method uses a pyannote-based pipeline to identify distinct speakers
        in the audio and to determine the time intervals during which each
        speaker is active. The results are written to a CSV file and returned
        for downstream processing.

        Parameters
        ----------
        audio_path : str
            Path to the input audio file to be analyzed.
        csv_output : str, optional
            Destination path for the diarization CSV file. If None, the output
            path is derived from ``audio_path`` by replacing its extension with
            ``.csv``.

        Returns
        -------
        str
            Path to the generated CSV file containing diarization segments and
            speaker labels.

        Raises
        ------
        FileNotFoundError
            If ``audio_path`` does not exist.

        Examples
        --------
        >>> transcriber = AudioTranscriber(hf_token="hf_xxx")
        >>> csv_path = transcriber.diarize("audio.wav")
        >>> print(csv_path)
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        if csv_output is None:
            csv_output = audio_path.rsplit('.', 1)[0] + ".csv"

        if self.use_progress_bars:
            diarize_audio_file_with_bar(audio_path, self.hf_token, csv_output, self.logger_callback)
        else:
            diarize_audio_file(audio_path, self.hf_token, csv_output, self.logger_callback)

        return csv_output

    def transcribe(
        self,
        audio_path: str,
        csv_path: str,
        txt_output: Optional[str] = None,
        show_output: bool = False
    ) -> str:
        """
        Transcribe an audio file and assign speaker labels.

        This method combines Whisper-based speech recognition with the
        speaker segmentation produced by the diarization stage. Each
        spoken segment is attributed to a speaker and written to a
        timestamped transcript file.

        Parameters
        ----------
        audio_path : str
            Path to the input audio file to be transcribed.
        csv_path : str
            Path to the diarization CSV file produced by :meth:`diarize`.
        txt_output : str, optional
            Destination path for the transcript file. If None, the output
            path is derived from ``audio_path`` by replacing its extension
            with ``.txt``.
        show_output : bool, optional
            If True, the generated transcript will also be printed to
            standard output.

        Returns
        -------
        str
            Path to the generated transcript file (TXT format).

        Raises
        ------
        FileNotFoundError
            If ``audio_path`` does not exist.
        FileNotFoundError
            If ``csv_path`` does not exist.

        Examples
        --------
        >>> transcriber = AudioTranscriber(hf_token="hf_xxx")
        >>> txt_path = transcriber.transcribe("audio.wav", "audio.csv")
        >>> print(txt_path)
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Diarization CSV not found: {csv_path}")

        if txt_output is None:
            txt_output = audio_path.rsplit('.', 1)[0] + ".txt"

        if self.use_progress_bars:
            definir_hablantes_with_bar(
                audio_file=audio_path,
                diarization_csv=csv_path,
                whisper_model=self.whisper_model,
                txt_filename=txt_output,
                mostrar_resultado=show_output,
                logger_callback=self.logger_callback
            )
        else:
            definir_hablantes(
                audio_file=audio_path,
                diarization_csv=csv_path,
                whisper_model=self.whisper_model,
                txt_filename=txt_output,
                mostrar_resultado=show_output,
                logger_callback=self.logger_callback
            )

        return txt_output

# %%
# ========================================== CLI INTERFACE ===========================================
# %%
def main():
    """
    Entry point for the AudioTranscriber command-line interface.

    This function implements the full command-line workflow for processing
    audio and video files into speaker-labeled transcripts. It supports both
    CLI and GUI execution modes and provides options to control the Whisper
    model, progress display, and output verbosity.

    When executed in CLI mode, the function performs the following steps:

    1. Parse command-line arguments.
    2. Validate input file and authentication token.
    3. Instantiate an :class:`AudioTranscriber`.
    4. Run the appropriate processing pipeline (video or audio).
    5. Display execution results and timing information.

    If the ``--gui`` flag is provided, the graphical interface is launched
    instead of running the CLI pipeline.

    Parameters
    ----------
    None

    Returns
    -------
    None

    Raises
    ------
    SystemExit
        If argument parsing fails, required arguments are missing, or a
        processing error occurs.

    Examples
    --------
    Process a video using the default Whisper model:

    >>> python audio_transcript.py meeting.mp4

    Use a different Whisper model:

    >>> python audio_transcript.py meeting.mp4 --whisper-model medium

    Launch the GUI instead of the CLI:

    >>> python audio_transcript.py --gui
    """
    import argparse

    # Start measuring total execution time
    script_start_time = time.time()

    # Get the script name
    script_name = os.path.basename(sys.argv[0])

    # Create argument parser
    parser = argparse.ArgumentParser(
        prog=script_name,
        description="Process videos/audios to generate transcriptions with speaker diarization",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Usage examples:
  # Process a complete video (extract audio + diarize + transcribe)
  python {script_name} video.mp4

  # Process only a WAV audio file
  python {script_name} audio.wav

  # Specify Whisper model
  python {script_name} video.mp4 --whisper-model medium

  # Use Hugging Face token from environment variable
  set HUGGINGFACE_TOKEN=hf_xxx...
  python {script_name} video.mp4

  # Launch GUI mode
  python {script_name} --gui
        """
    )

    parser.add_argument(
        "input_file",
        nargs='?',
        help="Path to the video file (.mp4, .avi, .mov) or audio (.wav) to process"
    )

    parser.add_argument(
        "--whisper-model",
        default="base",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model to use (default: base)"
    )

    parser.add_argument(
        "--token",
        default=None,
        help="Hugging Face token (if not provided, uses HUGGINGFACE_TOKEN environment variable)"
    )

    parser.add_argument(
        "--show-output",
        action="store_true",
        help="Display transcription in console in addition to saving it"
    )

    parser.add_argument(
        "--no-progress-bars",
        action="store_true",
        help="Disable progress bars during processing"
    )

    parser.add_argument(
        "--gui",
        action="store_true",
        help="Launch GUI mode instead of CLI"
    )

    # Parse arguments
    args = parser.parse_args()

    # If GUI mode is requested, launch the GUI
    if args.gui:
        try:
            from src.interfaces.gui import build_gui
            build_gui()
            return
        except ImportError as e:
            print(f"ERROR: Could not import GUI module: {e}")
            print("Make sure atm_gui.py is in the same directory.")
            sys.exit(1)

    # If no input file provided and not GUI mode, show help
    if not args.input_file:
        parser.print_help()
        sys.exit(1)

    # Suppress warnings
    import warnings
    warnings.filterwarnings("ignore")

    # Determine the token to use
    hf_token = args.token or os.getenv("HUGGINGFACE_TOKEN")

    if not hf_token:
        print("ERROR: Hugging Face token not found.")
        print("Options:")
        print("  1. Use --token your_token")
        print("  2. Set environment variable: set HUGGINGFACE_TOKEN=your_token")
        sys.exit(1)

    # Verify that the file exists
    if not os.path.exists(args.input_file):
        print(f"ERROR: The file '{args.input_file}' does not exist.")
        sys.exit(1)

    # Create transcriber instance
    try:
        transcriber = AudioTranscriber(
            hf_token=hf_token,
            whisper_model=args.whisper_model,
            use_progress_bars=not args.no_progress_bars
        )
    except ValueError as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    # Determine if it's a video or audio file
    file_ext = os.path.splitext(args.input_file)[1].lower()

    try:
        if file_ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm']:
            # It's a video - process everything
            result = transcriber.process_video(
                args.input_file,
                show_output=args.show_output
            )
            audio_file = result['wav_file']
            csv_file = result['csv_file']
            txt_file = result['txt_file']
        elif file_ext in ['.wav', '.mp3', '.ogg', '.flac', '.m4a']:
            # It's an audio file - use directly
            result = transcriber.process_audio(
                args.input_file,
                show_output=args.show_output
            )
            audio_file = args.input_file
            csv_file = result['csv_file']
            txt_file = result['txt_file']
        else:
            print(f"ERROR: Unsupported file format: {file_ext}")
            print("Supported formats: .mp4, .avi, .mov, .mkv, .wav, .mp3")
            sys.exit(1)
    except Exception as e:
        print(f"\nERROR during processing: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Calculate total execution time
    script_end_time = time.time()
    total_elapsed = script_end_time - script_start_time
    hours = int(total_elapsed // 3600)
    minutes = int((total_elapsed % 3600) // 60)
    seconds = int(total_elapsed % 60)

    print("\n" + "="*60)
    print("PROCESS COMPLETED SUCCESSFULLY")
    print("="*60)
    print(f"Audio processed: {audio_file}")
    print(f"Diarization saved to: {csv_file}")
    print(f"Transcription TXT: {txt_file}")
    print(f"\nTotal execution time: {hours:02d}:{minutes:02d}:{seconds:02d} (HH:MM:SS)")

# %%
#>pylint AudioTranscript.py
#
#------------------------------------------------------------------
#Your code has been rated at 8.06/10
# %%
if __name__ == "__main__":
    main()

# %%