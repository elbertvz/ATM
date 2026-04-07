#!/usr/bin/env python
# coding: utf-8


# %%
# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# Name         : Audio_To_Minutes.py
# DataSet      : Audio / Video files (user-provided)
# Location     : C:\Users\evillarreal\OneDrive - Infinite Computer Solutions (India) Limited\Documents\08 GitHub\meeting-minutes-app\Audio_To_Minutes.py
# Create date  : 2026-01-14
# Description  :
#     Core transcription and diarization engine for the Audio-to-Minutes system.
#     This module implements the full media-to-text pipeline, including:
#
#       - FFmpeg configuration and media handling
#       - Audio extraction from video sources
#       - Speaker diarization using pyannote.audio
#       - Speech-to-text transcription using Whisper
#       - Speaker-aware transcript reconstruction
#       - Duration-based progress bars for long-running operations
#       - Reusable API functions and CLI entry point
#
#     This file represents the Domain and Service layers of the application.
#     It is designed to be used both as a standalone CLI tool and as a
#     callable backend by the graphical interface (atm_gui.py).
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-14   :
#              Initial version. Implemented complete audio/video processing
#              pipeline with diarization, Whisper transcription, progress
#              bars, and CLI entry point.
# ==========================================================================================

# %%
"""
Audio-to-Minutes (ATM): media transcription pipeline with speaker diarization.

This module implements a complete command-line and library-grade pipeline for
converting audio or video files into speaker-labeled transcriptions. It combines
audio extraction, speaker diarization, and speech-to-text transcription into a
single, reproducible workflow designed for both interactive use (e.g., Jupyter)
and production CLI execution.

Core capabilities
-----------------
The module provides an end-to-end workflow:

1. **Media handling**
- Accepts both video (e.g., MP4, MKV, AVI) and audio (e.g., WAV, MP3) inputs.
- When a video is provided, its audio track is extracted to MP3 and WAV.

2. **Speaker diarization**
- Uses ``pyannote.audio`` (``speaker-diarization-3.1``) to identify who speaks
    at each time interval.
- Results are stored in a CSV file with ``start``, ``end``, and ``speaker`` columns.

3. **Speech-to-text transcription**
- Uses OpenAI Whisper to transcribe the audio with word-level timestamps.
- Combines Whisper output with diarization data to assign each spoken segment
    to a detected speaker.

4. **Output generation**
- Produces a human-readable text transcript with time ranges and speaker labels.
- Optionally prints the transcript to the console.
- (SRT subtitle generation logic exists but is currently disabled.)

5. **User feedback**
- Provides duration-based progress bars for long-running steps
    (audio extraction, diarization, transcription).
- Supports pluggable logging via callback functions for GUI or notebook use.

Execution modes
---------------
The module is designed to operate in two modes:

- **Library mode**
When imported, all functions are available for programmatic use without
triggering any CLI behavior.

- **CLI mode**
When executed as a script (and not inside Jupyter), the command-line interface
defined in ``cli_main`` is activated, allowing users to process a file with:

- Input path (audio or video)
- Whisper model selection
- Hugging Face token
- Optional display of transcription output

External dependencies
---------------------
This module relies on several heavyweight libraries that are imported lazily
only when needed:

- ``moviepy`` and FFmpeg for audio/video handling
- ``pyannote.audio`` and ``torch`` for speaker diarization
- ``whisper`` for speech-to-text transcription
- ``pandas`` for tabular diarization data
- ``tqdm`` for progress bars

FFmpeg is automatically configured at runtime via ``setup_ffmpeg_path`` to allow
bundled or standalone execution (e.g., when packaged with PyInstaller).

Environment requirements
------------------------
A Hugging Face token is required for diarization. It can be provided via:

- The ``--token`` CLI argument
- The ``HUGGINGFACE_TOKEN`` environment variable
- A preconfigured fallback variable inside the module

High-level entry points
----------------------
The main public entry points are:

- ``process_file`` — Run the full pipeline on a single media file.
- ``extract_audio_from_video_with_bar`` — Extract audio with a progress bar.
- ``diarize_audio_file_with_bar`` — Run diarization with a progress bar.
- ``definir_hablantes_with_bar`` — Transcribe and assign speakers with a progress bar.
- ``cli_main`` — Command-line interface entry point.

Together, these functions allow the module to be used both as a reusable
Python library and as a production-ready CLI tool for creating
speaker-aware transcripts from media files.
"""

# %%
# =============================== LIGHTWEIGHT IMPORTS (always loaded) ================================
# %%
# ============ These imports are fast and needed for basic functionality and CLI parsing =============
# %%
import os
import sys
import time
import re
import threading
from datetime import timedelta, datetime
from typing import Dict, List, Union, Tuple, Optional, Any, Callable
from dotenv import load_dotenv

# %%
# ==================== FFMPEG CONFIGURATION ====================
# %%
def setup_ffmpeg_path() -> bool:
    """
    Configure the local FFmpeg binary for MoviePy and imageio.

    This function detects whether the application is running as a bundled
    executable (for example, built with PyInstaller) or as a regular Python
    script, and determines the appropriate base directory accordingly.
    It then locates the bundled FFmpeg binary inside the application's
    ``codecs`` directory and configures the process environment so that
    MoviePy and imageio can use it.

    The configuration affects only the current process. No system-wide
    environment variables are modified and no administrator privileges
    are required.

    Parameters
    ----------
    None

    Returns
    -------
    bool
        True if a local FFmpeg executable was found and successfully
        configured. False if the bundled FFmpeg was not found and the
        application will attempt to use a system-installed FFmpeg.

    Notes
    -----
    - This function must be called **before** importing MoviePy or any
      library that depends on FFmpeg.
    - The PATH modification is applied only to the running process and
      is discarded when the application exits.
    - The ``IMAGEIO_FFMPEG_EXE`` environment variable is set to explicitly
      point to the bundled FFmpeg executable.

    Examples
    --------
    >>> setup_ffmpeg_path()
    True
    >>> from moviepy import VideoFileClip
    """
    # Detect whether running as a bundled executable or a normal Python script
    if getattr(sys, 'frozen', False):
        # PyInstaller executable
        app_dir = os.path.dirname(sys.executable)
    else:
        # Normal Python script
        app_dir = os.path.dirname(os.path.abspath(__file__))

    # Build the path to FFmpeg (relative to the application location)
    if sys.platform == "win32":
        # Windows path: codecs/ffmpeg_windows/.../bin/ffmpeg.exe
        ffmpeg_dir = os.path.join(app_dir, 'codecs', 'ffmpeg_windows', 'ffmpeg-master-latest-win64-gpl-shared', 'bin')
        binary_name = "ffmpeg.exe"
    else:
        # Linux path: codecs/ffmpeg_linux/.../ffmpeg
        ffmpeg_dir = os.path.join(app_dir, 'codecs', 'ffmpeg_linux', 'ffmpeg-7.0.2-amd64-static')
        binary_name = "ffmpeg"

    ffmpeg_exe = os.path.join(ffmpeg_dir, binary_name)

    # Check that FFmpeg exists
    if os.path.exists(ffmpeg_exe):
        # Add to the current process PATH (NOT the system PATH)
        # This allows any library to find FFmpeg
        os.environ['PATH'] = ffmpeg_dir + os.pathsep + os.environ.get('PATH', '')

        # Also set the imageio-specific variable (used by MoviePy)
        # This is the preferred way used by imageio-ffmpeg
        os.environ['IMAGEIO_FFMPEG_EXE'] = ffmpeg_exe

        return True
    else:
        # FFmpeg not found locally - check if it's in system PATH
        import shutil
        if shutil.which("ffmpeg"):
            return True

        print(f"Warning: FFmpeg not found at {ffmpeg_exe}")
        print("The application will try to use system FFmpeg if available.")
        return False


# %%
# Configure FFmpeg BEFORE importing moviepy
# This call must be placed here, before any moviepy import
_ffmpeg_configured = setup_ffmpeg_path()


# %%
# ==================== LOGGER HELPER ====================
# %%
def _log(message: str, logger_callback: Optional[Callable[[str], None]] = None) -> None:
    """
    Log a message either to standard output or through a user-provided callback.

    This utility function provides a unified way to emit log messages without
    binding the code to a specific logging backend. If a callback is supplied,
    the message is delegated to that callable; otherwise, it is written to
    standard output via ``print``.

    Parameters
    ----------
    message : str
        The message to be logged. It is passed verbatim to the callback or printed
        to standard output.
    logger_callback : callable, optional
        A callable that accepts a single string argument. If provided, this
        function will be invoked with ``message`` instead of printing it. This
        allows integration with custom loggers, GUI consoles, file writers, or
        structured logging systems.

    Returns
    -------
    None
        This function does not return a value. Its only effect is emitting the
        message through the selected output mechanism.

    Notes
    -----
    - If ``logger_callback`` is ``None``, the function falls back to ``print``,
    writing the message to standard output.
    - No formatting, timestamping, or severity levels are applied; such concerns
    are expected to be handled by the callback if needed.
    - Any exception raised by ``logger_callback`` will propagate to the caller.

    Examples
    --------
    Log to the console (default behavior):

    >>> _log("Processing started")
    Processing started

    Log using a custom callback:

    >>> messages = []
    >>> _log("Hello", logger_callback=messages.append)
    >>> messages
    ['Hello']
    """
    if logger_callback is not None:
        logger_callback(message)
    else:
        print(message)


# %%
# ==================== CONSTANTS ====================
# %%
load_dotenv()
HF_TOKEN = os.getenv("HUGGINGFACE_TOKEN")
#transcript_subtitles = ""  # Leave empty - users should provide their own token
transcript_subtitles = HF_TOKEN
#video_path = "202510101130 Restriccions Snowflake/video.mp4"

MAX_CHARS_PER_LINE = 42
MAX_LINES = 2
MAX_CHARS_TOTAL = MAX_CHARS_PER_LINE * MAX_LINES
CPS = 18


# %%
# ==================== UTILITY FUNCTIONS (no heavy imports needed) ====================
# %%
def _read_media_duration(path: str) -> float:
    """
    Return the duration of an audio or video file in seconds.

    This helper inspects the file extension to determine whether the input
    represents a video or an audio stream and uses MoviePy to load the
    corresponding clip type. If the extension is not recognized, a heuristic
    fallback is applied: the function first attempts to open the file as a
    video, and if that fails, it retries as an audio file.

    Parameters
    ----------
    path : str
        Path to the media file (audio or video) whose duration is to be measured.

    Returns
    -------
    float
        The total duration of the media file, expressed in seconds.

    Raises
    ------
    OSError
        If the file cannot be opened or read by MoviePy.
    IOError
        If the underlying media file is inaccessible or corrupted.
    Exception
        Any exception raised by MoviePy when both video and audio loading fail.

    Notes
    -----
    - Supported video extensions include ``.mp4``, ``.mov``, ``.avi``, ``.mkv``,
    ``.flv``, and ``.webm``.
    - Supported audio extensions include ``.mp3``, ``.wav``, ``.ogg``,
    ``.flac``, and ``.m4a``.
    - For unknown extensions, the function attempts to load the file as a
    video first and falls back to audio if that fails.
    - The underlying MoviePy clip is always closed in a ``finally`` block to
    ensure file handles and resources are released, even if an error occurs.

    Examples
    --------
    Get the duration of a video file:

    >>> seconds = _read_media_duration("example_video.mp4")
    >>> round(seconds, 2)
    125.37

    Get the duration of an audio file:

    >>> _read_media_duration("song.wav")
    210.0
    """
    from moviepy.video.io.VideoFileClip import VideoFileClip
    from moviepy.audio.io.AudioFileClip import AudioFileClip
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".mp4", ".mov", ".avi", ".mkv", ".flv", ".webm"):
            clip = VideoFileClip(path)
        elif ext in (".mp3", ".wav", ".ogg", ".flac", ".m4a"):
            clip = AudioFileClip(path)
        else:
            # Heuristic: try video first, then fall back to audio
            try:
                clip = VideoFileClip(path)
            except Exception:
                clip = AudioFileClip(path)
        dur = float(clip.duration)
    finally:
        try:
            clip.close()
        except Exception:
            pass
    return dur


# %%
def duration_bar_with_process(
    media_file: str,
    process: Callable[..., Any],
    *args,
    message: str = "Processing",
    extra_factor: float = 1.10,
    update_interval: float = 0.1,
    **kwargs
) -> Tuple[float, Any]:
    """
    Run a callable while displaying a time-based progress bar tied to media duration.

    This helper estimates progress using the duration of an audio/video file and
    renders a `tqdm` progress bar whose *total* is derived from that duration. The
    work itself is executed in a background thread so the UI can refresh smoothly.

    Behavior overview
    -----------------
    1. The media duration is read from ``media_file`` using ``_read_media_duration``.
    2. A target bar duration is computed as ``duration * extra_factor``.
    3. The provided ``process`` callable is executed in a separate daemon thread.
    4. While the process runs:
    - The bar advances according to elapsed wall-clock time.
    - If elapsed time exceeds the planned bar total, the bar total is extended
        smoothly so the display remains consistent rather than "stuck" at 100%.
    5. If the process finishes early, the bar is completed immediately.
    6. The function returns the media duration and the result produced by ``process``.
    If ``process`` raises an exception, it is re-raised in the caller thread.

    Parameters
    ----------
    media_file : str
        Path to an audio or video file. The file must exist. The duration is used
        to set the expected total time of the progress bar.
    process : Callable[..., Any]
        The function representing the work to perform. It is called as
        ``process(*args, **kwargs)`` in a separate daemon thread. Any exception
        raised by this callable is captured and re-raised after the progress bar
        completes.
    *args : tuple
        Positional arguments forwarded to ``process``.
    message : str, default="Processing"
        Text displayed as the progress bar description.
    extra_factor : float, default=1.10
        Multiplier applied to the media duration to define the planned progress bar
        total (in seconds). Values greater than 1.0 give a buffer to reduce the
        likelihood that the bar reaches 100% before the process completes.
    update_interval : float, default=0.1
        Sleep interval (in seconds) between progress bar refreshes. Smaller values
        update the bar more frequently but may increase overhead.
    **kwargs : dict
        Keyword arguments forwarded to ``process``.

    Returns
    -------
    tuple[float, Any]
        A 2-tuple ``(media_duration_seconds, process_result)``, where:

        - ``media_duration_seconds`` is the duration of ``media_file`` in seconds.
        - ``process_result`` is the value returned by ``process(*args, **kwargs)``.

    Raises
    ------
    FileNotFoundError
        If ``media_file`` does not exist.
    Exception
        Re-raises any exception raised by ``process``.
    Exception
        Any exception raised while reading the media duration (via
        ``_read_media_duration``) is propagated.

    Notes
    -----
    - The progress bar represents elapsed time relative to an expected total derived
    from the media duration; it does *not* measure actual progress of ``process``.
    - If the process takes longer than ``duration * extra_factor``, the progress bar
    total is increased to the current elapsed time to avoid saturating at 100%.
    - The worker thread is created as a daemon; however, the function still calls
    ``thread.join()`` to ensure the callable has completed before returning.
    - The function prints a summary line including the media duration and measured
    elapsed time after completion.

    Examples
    --------
    Display a duration-based bar while running a function that processes a media file:

    >>> def transcribe(path: str) -> str:
    ...     # expensive work here
    ...     return "ok"
    ...
    >>> dur, result = duration_bar_with_process(
    ...     "meeting.wav",
    ...     transcribe,
    ...     "meeting.wav",
    ...     message="Transcribing",
    ...     extra_factor=1.2,
    ... )
    >>> isinstance(dur, float), result
    (True, 'ok')

    Pass additional keyword arguments to the worker function:

    >>> def process_media(path: str, language: str = "en"):
    ...     return (path, language)
    ...
    >>> duration_bar_with_process(
    ...     "clip.mp4",
    ...     process_media,
    ...     "clip.mp4",
    ...     language="es",
    ...     message="Analyzing",
    ... )[1]
    ('clip.mp4', 'es')
    """
    from tqdm import tqdm

    if not os.path.exists(media_file):
        raise FileNotFoundError(f"File not found: {media_file}")

    duration = _read_media_duration(media_file)
    target_bar = max(duration * extra_factor, 0.1)  # prevent total=0

    # Run the process in a thread and capture result/exception
    finished = threading.Event()
    result_holder: dict = {"result": None, "exc": None}

    def runner():
        try:
            result_holder["result"] = process(*args, **kwargs)
        except Exception as e:
            result_holder["exc"] = e
        finally:
            finished.set()

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()

    start_time = time.monotonic()
    with tqdm(
        total=target_bar,
        desc=message,
        bar_format="{l_bar}{bar}| {n:.1f}/{total:.1f}s [{elapsed}<{remaining}]",
        ncols=80,
    ) as pbar:
        while True:
            elapsed = time.monotonic() - start_time

            # If the process has finished, complete the bar and break
            if finished.is_set():
                pbar.update(pbar.total - pbar.n)
                break

            # If still running, update bar based on elapsed time
            # and extend total if it surpasses the planned duration
            if elapsed > pbar.total:
                pbar.total = elapsed  # smooth extension of total time

            pbar.update(elapsed - pbar.n)
            time.sleep(update_interval)

    # Wait for the thread to finish and propagate exception if any
    thread.join()
    if result_holder["exc"] is not None:
        raise result_holder["exc"]

    # Informative message
    print(
        f"\nMedia duration: {str(timedelta(seconds=duration))} "
        f"({duration:.2f}s) | Elapsed time: {time.monotonic() - start_time:.2f}s"
    )

    return duration, result_holder["result"]


# %%
def fecha_actual_formato() -> str:
    """
    Return the current date and time formatted as a compact timestamp string.

    The timestamp is generated using the local system time and formatted as
    ``YYYYMMDDHHMMSS``, where the components represent year, month, day, hour,
    minute, and second respectively. This format is commonly used for filenames,
    unique identifiers, and chronological sorting.
    The format used is:
        - YYYY: four-digit year
        - MM: two-digit month (01-12)
        - DD: two-digit day (01-31)
        - HH: hour in 24-hour format (00-23)
        - MM: two-digit minutes (00-59)
        - SS: two-digit seconds (00-59)
    Returns
    -------
    str
        A string representing the current local date and time in
        ``YYYYMMDDHHMMSS`` format.

    Examples
    --------
    >>> fecha_actual_formato()
    '20250922113045'
    """
    return datetime.now().strftime("%Y%m%d%H%M%S")


# %%
def act_time() -> str:
    """
    Return the current local date and time as a formatted timestamp string.

    The timestamp is produced using the system's local time and formatted as
    ``YYYY-MM-DD HH:MM:SS``, which is a human-readable and lexicographically
    sortable representation commonly used in logs and audit trails.

    Uses the system's local time, formatted as follows:
    - YYYY: four-digit year
    - MM: two-digit month (01-12)
    - DD: two-digit day (01-31)
    - HH: hour in 24-hour format (00-23)
    - MM: two-digit minutes (00-59)
    - SS: two-digit seconds (00-59)
    
    Returns
    -------
    str
        The current local date and time formatted as ``YYYY-MM-DD HH:MM:SS``.

    Examples
    --------
    >>> act_time()
    '2025-09-22 11:25:43'
    """
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


# %%
def srt_time_to_timedelta(time_str: str) -> timedelta:
    """
    Converts an SRT format time string to a `timedelta` object.

    The expected format is one of the following:
        - "HH:MM:SS,mmm"  (example: "01:02:03,456")
        - "MM:SS,mmm"     (example: "02:03,456") → "00:" is assumed for hours

    Notes
    -----
    - If the string contains milliseconds with a dot (example "00:00:05.123"),
      it is automatically replaced with a comma to comply with the SRT standard.
    - If the format is invalid, the function will show a warning
      and return a zero `timedelta`.

    Parameters
    ----------
    time_str : str
        SRT format time string to convert.

    Returns
    -------
    timedelta
        `timedelta` object representing the equivalent duration of the given time.
        If the format is invalid, returns a `timedelta(0)`.

    Examples
    --------
    >>> srt_time_to_timedelta("01:02:03,456")
    datetime.timedelta(seconds=3723, microseconds=456000)

    >>> srt_time_to_timedelta("02:03,456")
    datetime.timedelta(seconds=123, microseconds=456000)

    >>> srt_time_to_timedelta("tiempo_invalido")
    Warning: Unexpected time format 'tiempo_invalido'. Zero time will be used.
    datetime.timedelta(0)
    """
    time_str = time_str.replace('.', ',') # Ensure milliseconds use a comma
    if time_str.count(':') == 1: # If the format is MM:SS,mmm
        time_str = "00:" + time_str

    try:
        hours, minutes, seconds_mil = time_str.split(':')
        seconds, milliseconds = seconds_mil.split(',')
        return timedelta(
            hours=int(hours),
            minutes=int(minutes),
            seconds=int(seconds),
            milliseconds=int(milliseconds)
        )
    except ValueError:
        print(f"Warning: Unexpected time format '{time_str}'. Zero time will be used.")
        return timedelta()


# %%
def timedelta_to_srt_time(td: timedelta) -> str:
    """
    Converts a `timedelta` object into an SRT format time string.

    The generated format is: "HH:MM:SS,mmm"
        - HH: hours in two digits (00-...)
        - MM: minutes in two digits (00-59)
        - SS: seconds in two digits (00-59)
        - mmm: milliseconds in three digits (000-999)

    Parameters
    ----------
    td : timedelta
        `datetime.timedelta` object representing the duration to convert.

    Returns
    -------
    Time string in SRT format "HH:MM:SS,mmm".

    Examples
    --------
    >>> from datetime import timedelta
    >>> timedelta_to_srt_time(timedelta(hours=1, minutes=2, seconds=3, milliseconds=456))
    '01:02:03,456'

    >>> timedelta_to_srt_time(timedelta(seconds=75, milliseconds=9))
    '00:01:15,009'
    """
    total_seconds = td.total_seconds()
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = td.microseconds // 1000
    return f"{int(hours):02}:{int(minutes):02}:{int(seconds):02},{int(milliseconds):03}"


# %%
def split_long_subtitle(subtitle_block: Dict[str, str]) -> List[Dict[str, str]]:
    """
    Reviews a subtitle block. If the text is too long or
    requires more reading time than available, it splits it into
    smaller blocks and adjusts the times proportionally.

    The logic is as follows:
    1. Converts start and end times to `timedelta`.
    2. Calculates the original duration and number of characters.
    3. Checks if the text can be displayed in full based on:
       - `MAX_CHARS_TOTAL`: maximum characters allowed per block.
       - `CPS`: reading speed (characters per second).
    4. If it doesn't comply, it splits the text into fragments by words.
    5. Assigns each fragment a time proportional to its character count
       relative to the total of the original block.
    6. Generates new subtitle blocks with adjusted times.

    Parameters
    ----------
    subtitle_block : dict
        Dictionary representing a subtitle block, with the keys:
        - 'number' : int or str  
            Subtitle sequence number.  
        - 'start' : str  
            Start time in SRT format ("HH:MM:SS,mmm").  
        - 'end' : str  
            End time in SRT format ("HH:MM:SS,mmm").  
        - 'text' : str  
            Subtitle text.  

    Required global variables
    -----------------------------
    - CPS : int or float  
        Maximum reading speed in characters per second.  
    - MAX_CHARS_TOTAL : int  
        Character limit per subtitle.  

    Returns
    -------
    list of dict
        List of subtitle blocks. Each block is a dictionary
        with the keys:
        - 'number' : same as the original number.  
        - 'start' : fragment start time in SRT format.  
        - 'end' : fragment end time in SRT format.  
        - 'text' : fragment text.  

    Example
    -------
    >>> split_long_subtitle({
    ...     'number': 1,
    ...     'start': "00:00:01,000",
    ...     'end': "00:00:05,000",
    ...     'text': "This is a subtitle that is too long to be displayed all at once."
    ... })
    [
        {
            'number': 1,
            'start': '00:00:01,000',
            'end': '00:00:03,000',
            'text': 'This is a subtitle that is too long'
        },
        {
            'number': 1,
            'start': '00:00:03,000',
            'end': '00:00:05,000',
            'text': 'to be displayed all at once.'
        }
    ]
    """
    start_td = srt_time_to_timedelta(subtitle_block['start'])
    end_td = srt_time_to_timedelta(subtitle_block['end'])
    duration_td = end_td - start_td

    text = subtitle_block['text']
    num_chars = len(text)

    required_time = timedelta(seconds=num_chars / CPS)
    if num_chars <= MAX_CHARS_TOTAL and duration_td >= required_time:
        return [subtitle_block]

    words = text.split()
    chunks = []
    current_chunk = ""

    for word in words:
        if len(current_chunk) + len(word) + 1 > MAX_CHARS_TOTAL:
            chunks.append(current_chunk.strip())
            current_chunk = word
        else:
            if current_chunk:
                current_chunk += " " + word
            else:
                current_chunk = word
    if current_chunk:
        chunks.append(current_chunk.strip())

    new_subtitle_blocks = []
    current_time_td = start_td
    total_chars_original = len(text)

    for i, chunk in enumerate(chunks):
        chunk_chars = len(chunk)
        proportion = chunk_chars / total_chars_original if total_chars_original > 0 else 0
        chunk_duration_td = duration_td * proportion

        chunk_start_time = current_time_td
        chunk_end_time = current_time_td + chunk_duration_td

        if i == len(chunks) - 1:
            chunk_end_time = end_td

        new_subtitle_blocks.append({
            'number': subtitle_block['number'],
            'start': timedelta_to_srt_time(chunk_start_time),
            'end': timedelta_to_srt_time(chunk_end_time),
            'text': chunk
        })
        current_time_td = chunk_end_time

    return new_subtitle_blocks


# %%
def parse_srt_file(file_path: str) -> List[Dict[str, str]]:
    """
    Reads an SRT format subtitle file and converts it into
    a list of structured blocks.

    The expected format for each subtitle block is:
        1. A sequence number (integer).
        2. A line with start and end times in the format:
           "HH:MM:SS,mmm --> HH:MM:SS,mmm"
        3. One or more lines of text.
        4. A blank line separating blocks.

    Parameters
    ----------
    file_path : str
        Path to the SRT file to be parsed. It must be UTF-8 encoded.

    Returns
    -------
    list of dict
        List of subtitle blocks. Each block is a dictionary with the keys:
        - 'number' : int  
            Subtitle sequence number.  
        - 'start' : str  
            Start time in SRT format ("HH:MM:SS,mmm").  
        - 'end' : str  
            End time in SRT format ("HH:MM:SS,mmm").  
        - 'text' : str  
            Subtitle text (may contain line breaks).  

    Warnings
    ------------
    - If the timeline does not follow the expected format, the block is skipped
      and a message is shown in the console.  

    Example
    -------
    Assuming an `ejemplo.srt` file with the content:

    1
    00:00:01,000 --> 00:00:04,000
    Hello world

    2
    00:00:05,000 --> 00:00:07,000
    This is another subtitle

    >>> parse_srt_file("ejemplo.srt")
    [
        {
            'number': 1,
            'start': '00:00:01,000',
            'end': '00:00:04,000',
            'text': 'Hello world'
        },
        {
            'number': 2,
            'start': '00:00:05,000',
            'end': '00:00:07,000',
            'text': 'This is another subtitle'
        }
    ]
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    blocks = []
    # Flexible regular expression to capture SRT blocks
    pattern = re.compile(r'(\d+)\n(.*?\s*-->\s*.*?)\n([\s\S]*?)(?=\n\n|\Z)', re.MULTILINE)

    for match in pattern.finditer(content):
        number = int(match.group(1))
        time_line = match.group(2).strip()
        text = match.group(3).strip()

        try:
            start, end = [t.strip() for t in time_line.split('-->')]
            blocks.append({
                'number': number,
                'start': start,
                'end': end,
                'text': text
            })
        except ValueError:
            print(f"Warning: Skipping block #{number} due to a malformed timeline: '{time_line}'")

    return blocks


# %%
def process_srt_file(input_file: str, output_file: str) -> None:
    """
    Processes an SRT subtitle file, fixes subtitles that are too long or too fast,
    and generates a corrected file.

    Workflow
    --------
    1. Reads the input file using `parse_srt_file`.
    2. Reviews each block with `split_long_subtitle`:
       - If the block is valid (meets character and CPS limits), it is kept.
       - If not, it is split into multiple blocks with adjusted timings.
    3. Generates a new SRT file with corrected sequential numbering.

    Parameters
    ----------
    input_file : str
        Path to the original SRT file to be processed.  
        Must be encoded in UTF-8.

    output_file : str
        Path where the corrected SRT file will be saved.  
        Existing content will be overwritten if the file already exists.

    Returns
    -------
    None
        The function does not return anything.  
        The result is saved directly in `output_file`.

    Side Effects
    -------------
    - Prints messages to the console about reading and writing progress.
    - Creates or overwrites the file specified in `output_file`.

    Example
    -------
    >>> process_srt_file("entrada.srt", "salida_corregida.srt")
    Reading subtitle file: entrada.srt...
    Processing completed. Writing to new file: salida_corregida.srt...
    Corrected SRT file successfully saved!
    """
    print(f"Reading subtitle file: {input_file}...")
    original_blocks = parse_srt_file(input_file)

    corrected_blocks = []
    for block in original_blocks:
        split_blocks = split_long_subtitle(block)
        corrected_blocks.extend(split_blocks)

    print(f"Processing completed. Writing to new file: {output_file}...")

    with open(output_file, 'w', encoding='utf-8') as f:
        new_counter = 1
        for block in corrected_blocks:
            f.write(f"{new_counter}\n")
            f.write(f"{block['start']} --> {block['end']}\n")
            f.write(f"{block['text']}\n\n")
            new_counter += 1

    print("Corrected SRT file successfully saved!")


# %%
def extract_audio_from_video(video_path: str, logger_callback: Optional[Callable[[str], None]] = None) -> Tuple[str, str]:
    """
    Extracts the audio from a video file and saves it in two formats:
    MP3 and WAV. The generated files are saved in the same directory as
    the original video, adding the suffixes "_resultado.mp3" and "_resultado.wav".

    In addition to performing the extraction, the function returns a tuple
    containing the paths of the created files.

    Parameters
    ----------
    video_path : str
        Path of the input video file. It must be a file supported
        by MoviePy (e.g., .mp4, .avi, .mov).
    logger_callback : callable, optional
        If provided, logs messages to this function instead of printing to console

    Returns
    -------
    tuple of str
        A tuple with the paths of the generated files:
        (ruta_mp3, ruta_wav)

    Side Effects
    -------------
    - Prints messages to the console about progress (or sends to logger_callback if provided).
    - Measures and displays the total execution time.
    - Creates output files in the same folder as the video.

    Example
    -------
    >>> extract_audio_from_video("Aliation/Alation.mp4")
    Starting process... 2025-09-22 12:34:56
    Loading video: Aliation/Alation.mp4...
    Extracting audio to MP3...
    ✅ Audio saved as MP3 in: Aliation/Alation_resultado.mp3
    Extracting audio to WAV...
    ✅ Audio saved as WAV in: Aliation/Alation_resultado.wav
    Process completed. The code took 2.45 seconds to execute. 2025-09-22 12:34:59
    ('Aliation/Alation_resultado.mp3', 'Aliation/Alation_resultado.wav')
    """
    # Lazy import: only load MoviePy when actually extracting audio
    from moviepy import VideoFileClip

    # --- START TIME MEASUREMENT ---
    start_time_total = time.time()
    _log(f"Starting process... {act_time()}", logger_callback)

    # Output path construction
    base_name = video_path.rsplit('.', 1)[0]
    output_path_mp3 = f"{base_name}_resultado.mp3"
    output_path_wav = f"{base_name}_resultado.wav"

    _log(f"Loading video: {video_path}...", logger_callback)

    try:
        video = VideoFileClip(video_path)

        # --- To extract as MP3 ---
        _log("Extracting audio to MP3...", logger_callback)
        video.audio.write_audiofile(output_path_mp3)
        _log(f"✅ Audio saved as MP3 in: {output_path_mp3}", logger_callback)

        # --- To extract as WAV ---
        _log("\nExtracting audio to WAV...", logger_callback)
        video.audio.write_audiofile(output_path_wav)
        _log(f"✅ Audio saved as WAV in: {output_path_wav}", logger_callback)

    finally:
        # It is good practice to close the clip to release resources
        if 'video' in locals():
            video.close()

    # --- END TIME MEASUREMENT ---
    end_time_total = time.time()
    duration = end_time_total - start_time_total
    _log(f"\nProcess completed. The code took {duration:.2f} seconds to execute. {act_time()}", logger_callback)

    return output_path_mp3, output_path_wav


# %%
def _extract_audio_from_video_silent(video_path: str) -> Tuple[str, str]:
    """
    Extract the audio track from a video file and save it as MP3 and WAV files.

    This silent helper loads the given video using MoviePy, extracts its audio
    stream, and writes two output files alongside the original video: one in MP3
    format and one in WAV format. No logging or console output is produced, making
    it suitable for use in progress-bar–driven or GUI-based workflows.

    Parameters
    ----------
    video_path : str
        Path to the video file from which the audio track will be extracted.

    Returns
    -------
    tuple[str, str]
        A 2-tuple ``(mp3_path, wav_path)`` containing the filesystem paths of the
        generated MP3 and WAV files, respectively.

    Raises
    ------
    OSError
        If the video file cannot be opened or the audio cannot be written.
    Exception
        Any exception raised by MoviePy during loading or audio export.

    Notes
    -----
    - The output files are created in the same directory as ``video_path`` and
    are named by appending ``_resultado`` before the file extension.
    - The underlying ``VideoFileClip`` object is always closed in a ``finally``
    block to ensure file handles and resources are released.

    Examples
    --------
    >>> mp3_file, wav_file = _extract_audio_from_video_silent("sample.mp4")
    >>> mp3_file.endswith("_resultado.mp3"), wav_file.endswith("_resultado.wav")
    (True, True)
    """
    from moviepy import VideoFileClip

    base_name = video_path.rsplit('.', 1)[0]
    output_path_mp3 = f"{base_name}_resultado.mp3"
    output_path_wav = f"{base_name}_resultado.wav"

    try:
        video = VideoFileClip(video_path)

        # Extract as MP3 (silent)
        video.audio.write_audiofile(output_path_mp3, logger=None)

        # Extract as WAV (silent)
        video.audio.write_audiofile(output_path_wav, logger=None)

    finally:
        if 'video' in locals():
            video.close()

    return output_path_mp3, output_path_wav


# %%
def extract_audio_from_video_with_bar(video_path: str, logger_callback: Optional[Callable[[str], None]] = None) -> Tuple[str, str]:
    """
    Extract the audio track from a video file while displaying a progress bar.

    This function wraps ``_extract_audio_from_video_silent`` with
    ``duration_bar_with_process`` to provide a time-based progress indicator
    derived from the video duration. Status messages are emitted either to the
    console or through an optional logging callback.

    Parameters
    ----------
    video_path : str
        Path to the video file from which the audio will be extracted.
    logger_callback : callable, optional
        A callable that accepts a single string argument. If provided, all status
        messages are routed through this callback instead of being printed to
        standard output.

    Returns
    -------
    tuple[str, str]
        A 2-tuple ``(mp3_path, wav_path)`` containing the paths to the generated
        MP3 and WAV audio files.

    Raises
    ------
    FileNotFoundError
        If ``video_path`` does not exist.
    Exception
        Any exception raised during media loading, audio extraction, or by the
        underlying processing thread is propagated.

    Notes
    -----
    - The progress bar duration is estimated as ``1.40 × video duration`` to
    reflect the typical overhead of audio extraction.
    - The actual extraction work runs in a background thread, while the main
    thread updates the progress bar.
    - Output files are created by ``_extract_audio_from_video_silent`` using the
    ``_resultado`` suffix in the same directory as the input video.

    Examples
    --------
    >>> mp3_file, wav_file = extract_audio_from_video_with_bar("clip.mp4")
    >>> mp3_file.endswith("_resultado.mp3") and wav_file.endswith("_resultado.wav")
    True
    """
    _log(f"Starting audio extraction from video... {act_time()}", logger_callback)

    _, result = duration_bar_with_process(
        media_file=video_path,
        process=_extract_audio_from_video_silent,
        video_path=video_path,
        message="Extracting audio",
        extra_factor=1.40  # Audio extraction typically takes 40% more than media duration
    )

    output_path_mp3, output_path_wav = result
    _log(f"✅ Audio saved as MP3 in: {output_path_mp3}", logger_callback)
    _log(f"✅ Audio saved as WAV in: {output_path_wav}", logger_callback)

    return output_path_mp3, output_path_wav


# %%
def diarize_audio_file(audio_file: str, token: str, output_csv_path: str, logger_callback: Optional[Callable[[str], None]] = None):
    """
    Performs speaker diarization on an audio file using
    the `pyannote/speaker-diarization-3.1` model and saves the result to a CSV file.

    Parameters
    ----------
    audio_file : str
        Path to the input audio file (e.g., WAV extracted from a video).
    token : str
        Hugging Face authentication token required to load the model.
    output_csv_path : str
        Path where the CSV file with the diarization results will be saved.
    logger_callback : callable, optional
        If provided, logs messages to this function instead of printing to console

    Returns
    -------
    pd.DataFrame
        DataFrame with speaker segments, with the columns:
        - 'start': segment start time (float, in seconds).
        - 'end'  : segment end time (float, in seconds).
        - 'speaker': detected speaker identifier.

    Side Effects
    -------------
    - Prints progress messages to the console (or sends to logger_callback if provided).
    - Measures and displays total execution time.
    - Creates a CSV file at the specified path.

    Example
    -------
    >>> diarize_audio_file(
    ...     audio_file="Aliation/audio_extraido.wav",
    ...     token="hf_xxx...",
    ...     output_csv_path="Aliation/resultado_diarizacion.csv"
    ... )
    Starting process... 2025-09-22 13:01:15
    Starting speaker diarization...
    Diarization completed.
    ✅ Diarization result saved in 'Aliation/resultado_diarizacion.csv'!
    Process completed. The code took 18.42 seconds to execute. 2025-09-22 13:01:34
    """
    # Lazy imports: only load heavy libraries when actually performing diarization
    import torch

    # Monkey-patch torch.load to default weights_only=False for pyannote compat.
    # PyTorch 2.6+ changed the default to True, but pyannote checkpoints contain
    # multiple custom classes that cannot all be enumerated for add_safe_globals.
    _orig_torch_load = torch.load
    def _patched_torch_load(f, *args, **kwargs):
        kwargs.setdefault('weights_only', False)
        return _orig_torch_load(f, *args, **kwargs)
    torch.load = _patched_torch_load

    from pyannote.audio import Pipeline
    import pandas as pd

    # --- START TIME MEASUREMENT ---
    start_time_total = time.time()
    _log(f"Starting process... {act_time()}", logger_callback)

    # --- PIPELINE LOADING ---
    _log("Starting speaker diarization...", logger_callback)
    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-3.1",
        #use_auth_token=token
        use_auth_token=token # evz
    )

    if torch.cuda.is_available():
        pipeline = pipeline.to("cuda")

    diarization_result = pipeline(audio_file)
    _log("Diarization completed.", logger_callback)

    # --- COMPATIBILITY CHECK FOR PYANNOTE OUTPUT ---
    if hasattr(diarization_result, 'itertracks'):
        tracks = diarization_result.itertracks(yield_label=True)
    elif hasattr(diarization_result, 'speaker_diarization') and hasattr(diarization_result.speaker_diarization, 'itertracks'):
        tracks = diarization_result.speaker_diarization.itertracks(yield_label=True)
    elif hasattr(diarization_result, 'annotation') and hasattr(diarization_result.annotation, 'itertracks'):
        tracks = diarization_result.annotation.itertracks(yield_label=True)
    else:
        # Debugging info for unknown return types (e.g. DiarizeOutput)
        _log(f"DEBUG: Unknown diarization result type: {type(diarization_result)}", logger_callback)
        _log(f"DEBUG: Attributes: {dir(diarization_result)}", logger_callback)
        raise AttributeError(f"Diarization result object ({type(diarization_result).__name__}) has no 'itertracks' attribute. Available attributes: {dir(diarization_result)}")

    # --- CONVERSION TO TABULAR FORMAT ---
    speaker_segments = []
    for turn, _, speaker in tracks:
        speaker_segments.append({
            'start': turn.start,
            'end': turn.end,
            'speaker': speaker
        })
    df_diarization = pd.DataFrame(speaker_segments)

    # --- SAVE RESULTS ---
    df_diarization.to_csv(output_csv_path, index=False)
    _log(f"\n✅ Diarization result saved in '{output_csv_path}'!", logger_callback)

    # --- END TIME MEASUREMENT ---
    end_time_total = time.time()
    duration = end_time_total - start_time_total
    _log(f"\nProcess completed. The code took {duration:.2f} seconds to execute. {act_time()}", logger_callback)

    return df_diarization


# %%
def _diarize_audio_file_silent(audio_file: str, token: str, output_csv_path: str):
    """
    Perform speaker diarization on an audio file and write the results to a CSV file.

    This silent helper uses the PyAnnote speaker diarization pipeline to identify
    speaker segments in the given audio. The resulting time intervals and speaker
    labels are collected into a pandas DataFrame and saved to disk as a CSV file,
    without producing any console output.

    Parameters
    ----------
    audio_file : str
        Path to the audio file to be diarized.
    token : str
        Hugging Face authentication token used to download and load the
        ``pyannote/speaker-diarization-3.1`` model.
    output_csv_path : str
        Path where the resulting diarization CSV file will be written.

    Returns
    -------
    pandas.DataFrame
        A DataFrame with one row per detected speaker segment and the columns
        ``start``, ``end``, and ``speaker``.

    Raises
    ------
    RuntimeError
        If the PyAnnote pipeline fails to initialize or run.
    IOError
        If the CSV file cannot be written.
    Exception
        Any exception raised by PyAnnote, PyTorch, or pandas during processing.

    Notes
    -----
    - If a CUDA-capable GPU is available, the pipeline is automatically moved to
    ``"cuda"`` to accelerate inference.
    - The CSV file is written with ``index=False`` and contains one row per
    contiguous speaker segment detected in the audio.
    - No logging or printing is performed; progress reporting is expected to be
    handled by the caller.
    """
    import torch

    # Monkey-patch torch.load to default weights_only=False for pyannote compat.
    # PyTorch 2.6+ changed the default to True, but pyannote checkpoints contain
    # multiple custom classes that cannot all be enumerated for add_safe_globals.
    _orig_torch_load = torch.load
    def _patched_torch_load(f, *args, **kwargs):
        kwargs.setdefault('weights_only', False)
        return _orig_torch_load(f, *args, **kwargs)
    torch.load = _patched_torch_load

    from pyannote.audio import Pipeline
    import pandas as pd

    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-3.1",
        use_auth_token=token # evz
    )

    if torch.cuda.is_available():
        pipeline = pipeline.to("cuda")

    diarization_result = pipeline(audio_file)

    # --- COMPATIBILITY CHECK FOR PYANNOTE OUTPUT ---
    if hasattr(diarization_result, 'itertracks'):
        tracks = diarization_result.itertracks(yield_label=True)
    elif hasattr(diarization_result, 'speaker_diarization') and hasattr(diarization_result.speaker_diarization, 'itertracks'):
        tracks = diarization_result.speaker_diarization.itertracks(yield_label=True)
    elif hasattr(diarization_result, 'annotation') and hasattr(diarization_result.annotation, 'itertracks'):
        tracks = diarization_result.annotation.itertracks(yield_label=True)
    else:
        # Silent version just raises exception with type info
        raise AttributeError(f"Diarization result object ({type(diarization_result).__name__}) has no 'itertracks' attribute. Attributes: {dir(diarization_result)}")

    speaker_segments = []
    for turn, _, speaker in tracks:
        speaker_segments.append({
            'start': turn.start,
            'end': turn.end,
            'speaker': speaker
        })
    df_diarization = pd.DataFrame(speaker_segments)
    df_diarization.to_csv(output_csv_path, index=False)

    return df_diarization


# %%
def diarize_audio_file_with_bar(audio_file: str, token: str, output_csv_path: str, logger_callback: Optional[Callable[[str], None]] = None):
    """
    Run speaker diarization on an audio file while displaying a duration-based progress bar.

    This function wraps ``_diarize_audio_file_silent`` with
    ``duration_bar_with_process`` to provide a visual indicator whose length is
    estimated from the audio duration. Status messages are optionally routed
    through a logging callback instead of being printed.

    Parameters
    ----------
    audio_file : str
        Path to the audio file on which speaker diarization will be performed.
    token : str
        Hugging Face authentication token required to load the PyAnnote
        diarization model.
    output_csv_path : str
        Path where the diarization results will be written as a CSV file.
    logger_callback : callable, optional
        A callable that accepts a single string argument. If provided, all status
        messages are sent to this callback rather than to standard output.

    Returns
    -------
    pandas.DataFrame
        A DataFrame containing the diarization results, with one row per detected
        speaker segment and the columns ``start``, ``end``, and ``speaker``.

    Raises
    ------
    FileNotFoundError
        If ``audio_file`` does not exist.
    Exception
        Any exception raised during diarization or by the underlying processing
        thread is propagated.

    Notes
    -----
    - The progress bar total is estimated as ``1.30 × audio duration`` to reflect
    the typical computational overhead of speaker diarization.
    - The actual diarization work runs in a background thread while the main
    thread updates the progress bar.
    - The CSV file is created by ``_diarize_audio_file_silent`` using the path
    provided in ``output_csv_path``.
    """
    _log(f"Starting speaker diarization... {act_time()}", logger_callback)

    _, result = duration_bar_with_process(
        media_file=audio_file,
        process=_diarize_audio_file_silent,
        audio_file=audio_file,
        token=token,
        output_csv_path=output_csv_path,
        message="Diarizing speakers",
        extra_factor=1.30  # Diarization typically takes 30% more than media duration
    )

    _log(f"✅ Diarization result saved in '{output_csv_path}'!", logger_callback)
    return result


# %%
def definir_hablantes(
    audio_file: str,
    diarization_csv: str,
    whisper_model: str = "base",
    txt_filename: Optional[str] = None,
    # srt_filename: Optional[str] = None,  # SRT generation disabled
    mostrar_resultado: bool = False,
    logger_callback: Optional[Callable[[str], None]] = None
) -> None:
    """
    Transcribes an audio file with Whisper, assigns speakers using a diarization CSV (pyannote),
    and exports results to .txt. It is the same flow as the original script, just
    encapsulated and parameterized (no logic changes).

    Parameters
    ----------
    audio_file : str
        Path to the audio file to transcribe (e.g., "audio.wav"). This path
        defines the default base folder for outputs and to resolve `diarization_csv`
        when a relative path is provided.
    diarization_csv : str
        Path to the diarization CSV with columns 'start', 'end', 'speaker'. It must be
        in the same folder as the audio; if relative, it will be resolved with respect to the
        audio's folder.
    whisper_model : str, optional
        Whisper model to load (default: "base").
    txt_filename : str | None, optional
        Output .txt file path. If None, it will be saved in the **same folder**
        as the audio with the **same base name as the audio** and `.txt` extension
        (e.g., `mi_audio.txt`).
    # srt_filename : str | None, optional  # SRT generation disabled
    #     Output .srt file path. If None, it will be saved in the **same folder**
    #     as the audio with the **same base name as the audio** and `.srt` extension
    #     (e.g., `mi_audio.srt`).
    mostrar_resultado : bool, optional
        If True, prints transcription to console
    logger_callback : callable, optional
        If provided, logs messages to this function instead of printing to console

    Return
    ------
    None
        Returns no value. Writes files and shows progress on the console.

    Existing requirements in your environment
    -----------------------------------------
    - `time`, `act_time`, `pd` (pandas), `whisper`, `torch`, `timedelta` (from `datetime`).
    - No new functions are added; the internal function `get_speaker_for_timestamp` is preserved.
    """
    # Lazy imports: only load heavy libraries when actually transcribing
    import pandas as pd
    import whisper
    import torch

    # --- Resolve base paths without changing the original logic ---
    audio_abs = os.path.abspath(audio_file)
    base_dir = os.path.dirname(audio_abs)

    ## If the CSV is relative, assume it is in the same directory as the audio
    #if not os.path.isabs(diarization_csv):
    #    diarization_csv = os.path.join(base_dir, diarization_csv)

    # Resolve CSV location according to what the user provided
    if not os.path.isabs(diarization_csv):
        # if the user provided ONLY the name (no subfolders), use it in the audio’s folder
        if os.path.dirname(diarization_csv) in ("", "."):
            diarization_csv = os.path.join(base_dir, os.path.basename(diarization_csv))
        else:
            # if subfolders were provided (e.g., "Video/file.csv"), respect them and make it absolute
            diarization_csv = os.path.abspath(diarization_csv)


    # Output defaults: same folder as the audio and same base name
    audio_stem = os.path.splitext(os.path.basename(audio_abs))[0]
    if txt_filename is None:
        txt_filename = os.path.join(base_dir, f"{audio_stem}.txt")
    # SRT generation disabled
    # if srt_filename is None:
    #     srt_filename = os.path.join(base_dir, f"{audio_stem}.srt")

    # ======================= HERE GOES YOUR ORIGINAL CODE =======================

    # --- START TIME MEASUREMENT ---
    start_time_total = time.time()
    _log(f"Starting process... {act_time()}", logger_callback)

    # --- CONFIGURATION (already resolved by parameters) ---
    audio_file = audio_abs
    whisper_model = whisper_model

    # --- 1. LOAD DIARIZATION RESULTS ---
    _log("Step 1: Loading diarization results from file...", logger_callback)
    df_diarization = pd.read_csv(diarization_csv)
    _log("Results loaded.", logger_callback)

    # --- 2. TRANSCRIPTION WITH WHISPER ---
    _log("\nStep 2: Starting transcription with Whisper...", logger_callback)
    model = whisper.load_model(whisper_model)
    transcription_result = model.transcribe(audio_file, word_timestamps=True, fp16=torch.cuda.is_available())
    _log("Transcription completed.", logger_callback)

    # --- 3. COMBINATION OF RESULTS (FINAL CORRECTED VERSION) ---
    _log("\nStep 3: Combining results...", logger_callback)

    # Helper to find the speaker (same logic; only parameter typing)
    def get_speaker_for_timestamp(timestamp: float):
        for _, row in df_diarization.iterrows():
            if row['start'] <= timestamp <= row['end']:
                return row['speaker']
        return "UNKNOWN"

    # Get all words in a single list
    all_words = [word for segment in transcription_result['segments'] for word in segment['words']]

    # If there are no words, exit
    if not all_words:
        _log("No words found in transcription.", logger_callback)
    else:
        final_transcript = []

        # --- IMPROVED LOGIC TO AVOID "UNKNOWN" AT THE BEGINNING ---
        # 1. Find the index of the first word with a KNOWN speaker
        first_known_speaker_index = -1
        for i, word_info in enumerate(all_words):
            speaker = get_speaker_for_timestamp(word_info['start'])
            if speaker != "UNKNOWN":
                first_known_speaker_index = i
                break

        # If everything is unknown, nothing can be done.
        if first_known_speaker_index == -1:
            _log("Warning: Could not identify any speaker in the transcription.", logger_callback)
            # Optional from the original (commented out): assign everything to 'UNKNOWN'
            # final_transcript.append({'speaker': 'UNKNOWN', 'text': transcription_result['text'], 'start': all_words[0]['start'], 'end': all_words[-1]['end']})
        else:
            # 2. Build the first segment, including initial unknown words
            first_known_word = all_words[first_known_speaker_index]
            current_segment_speaker = get_speaker_for_timestamp(first_known_word['start'])

            # Join the text of all words from the beginning up to the first known word
            initial_text = " ".join(word['word'] for word in all_words[:first_known_speaker_index + 1])

            current_segment_text = initial_text.strip()
            current_segment_start = all_words[0]['start'] # The start time is that of the FIRST word
            current_segment_end = first_known_word['end']

            # 3. Iterate over the remaining words starting from the one after the first known word
            for i in range(first_known_speaker_index + 1, len(all_words)):
                word_info = all_words[i]
                word_speaker = get_speaker_for_timestamp(word_info['start'])

                # If the speaker is the same (or unknown), continue the current segment
                if word_speaker == current_segment_speaker or word_speaker == "UNKNOWN":
                    current_segment_text += " " + word_info['word']
                    current_segment_end = word_info['end']
                else:
                    # If the speaker changes, save the current segment
                    final_transcript.append({
                        'speaker': current_segment_speaker,
                        'text': current_segment_text,
                        'start': current_segment_start,
                        'end': current_segment_end
                    })

                    # Start a new segment
                    current_segment_speaker = word_speaker
                    current_segment_text = word_info['word']
                    current_segment_start = word_info['start']
                    current_segment_end = word_info['end']

            # Save the last segment after the loop ends
            final_transcript.append({
                'speaker': current_segment_speaker,
                'text': current_segment_text,
                'start': current_segment_start,
                'end': current_segment_end
            })

    # --- 4. SHOW FINAL RESULT ---
    if mostrar_resultado:
        _log("\n--- FINAL TRANSCRIPTION WITH SPEAKER ---", logger_callback)
        for segment in final_transcript:
            start_time = str(timedelta(seconds=segment['start']))[:-3]
            end_time = str(timedelta(seconds=segment['end']))[:-3]
            _log(f"[{start_time} --> {end_time}] {segment['speaker']}: {segment['text'].strip()}", logger_callback)

    # --- 5. SAVE RESULTS TO FILES ---
    _log("\n--- Saving results to files ---", logger_callback)

    # 5.1 Save to text file (.txt)
    with open(txt_filename, 'w', encoding='utf-8') as f:
        for segment in final_transcript:
            start_time = str(timedelta(seconds=segment['start']))[:-3]
            end_time = str(timedelta(seconds=segment['end']))[:-3]
            line = f"[{start_time} --> {end_time}] {segment['speaker']}: {segment['text'].strip()}\n"
            f.write(line)
    _log(f"✅ Transcription saved to: {txt_filename}", logger_callback)
    # Remove double spaces from the file
    limpiar_espacios_dobles(txt_filename, True)

    # 5.2 Save to subtitle file (.srt) - DISABLED
    # with open(srt_filename, 'w', encoding='utf-8') as f:
    #     srt_counter = 1
    #     for segment in final_transcript:
    #         # Time format for SRT (HH:MM:SS,ms)
    #         start_time_srt = str(timedelta(seconds=segment['start']))[:-3].replace('.', ',')
    #         end_time_srt = str(timedelta(seconds=segment['end']))[:-3].replace('.', ',')
    #
    #         # Write the SRT block
    #         f.write(f"{srt_counter}\n")
    #         f.write(f"{start_time_srt} --> {end_time_srt}\n")
    #         f.write(f"{segment['speaker']}: {segment['text'].strip()}\n\n")
    #
    #         srt_counter += 1
    # print(f"✅ Subtitles saved to: {srt_filename}")
    # # Remove double spaces from the file
    # limpiar_espacios_dobles(srt_filename, True)

    # --- END TIME MEASUREMENT ---
    end_time_total = time.time()
    duration = end_time_total - start_time_total
    _log(f"\nProcess completed. The code took {duration:.2f} seconds to execute. {act_time()}", logger_callback)


# %%
def _definir_hablantes_silent(
    audio_file: str,
    diarization_csv: str,
    whisper_model: str = "base",
    # srt_filename: Optional[str] = None,  # SRT generation disabled
    txt_filename: Optional[str] = None,
    mostrar_resultado: bool = False
):
    """
    Silent version of definir_hablantes (minimal print statements) for use with progress bar.

    Transcribes an audio file with Whisper, assigns speakers using a diarization CSV (pyannote),
    and exports results to .txt. It is the same flow as the original script, just
    encapsulated and parameterized (no logic changes).

    Parameters
    ----------
    audio_file : str
        Path to the audio file to transcribe (e.g., "audio.wav"). This path
        defines the default base folder for outputs and to resolve `diarization_csv`
        when a relative path is provided.
    diarization_csv : str
        Path to the diarization CSV with columns 'start', 'end', 'speaker'. It must be
        in the same folder as the audio; if relative, it will be resolved with respect to the
        audio's folder.
    whisper_model : str, optional
        Whisper model to load (default: "base").
    txt_filename : str | None, optional
        Output .txt file path. If None, it will be saved in the **same folder**
        as the audio with the **same base name as the audio** and `.txt` extension
        (e.g., `mi_audio.txt`).
    # srt_filename : str | None, optional  # SRT generation disabled
    #     Output .srt file path. If None, it will be saved in the **same folder**
    #     as the audio with the **same base name as the audio** and `.srt` extension
    #     (e.g., `mi_audio.srt`).
    mostrar_resultado : bool, optional
        If True, prints transcription to console
    logger_callback : callable, optional
        If provided, logs messages to this function instead of printing to console

    Return
    ------
    None
        Returns no value. Writes files and shows progress on the console.

    Existing requirements in your environment
    -----------------------------------------
    - `time`, `act_time`, `pd` (pandas), `whisper`, `torch`, `timedelta` (from `datetime`).
    - No new functions are added; the internal function `get_speaker_for_timestamp` is preserved.
    """
    import pandas as pd
    import whisper
    import torch

    audio_abs = os.path.abspath(audio_file)
    base_dir = os.path.dirname(audio_abs)

    if not os.path.isabs(diarization_csv):
        if os.path.dirname(diarization_csv) in ("", "."):
            diarization_csv = os.path.join(base_dir, os.path.basename(diarization_csv))
        else:
            diarization_csv = os.path.abspath(diarization_csv)

    audio_stem = os.path.splitext(os.path.basename(audio_abs))[0]
    if txt_filename is None:
        txt_filename = os.path.join(base_dir, f"{audio_stem}.txt")

    audio_file = audio_abs

    df_diarization = pd.read_csv(diarization_csv)
    model = whisper.load_model(whisper_model)
    transcription_result = model.transcribe(audio_file, word_timestamps=True, fp16=torch.cuda.is_available())

    def get_speaker_for_timestamp(timestamp: float):
        for _, row in df_diarization.iterrows():
            if row['start'] <= timestamp <= row['end']:
                return row['speaker']
        return "UNKNOWN"

    all_words = [word for segment in transcription_result['segments'] for word in segment['words']]

    if not all_words:
        return None

    final_transcript = []
    first_known_speaker_index = -1
    for i, word_info in enumerate(all_words):
        speaker = get_speaker_for_timestamp(word_info['start'])
        if speaker != "UNKNOWN":
            first_known_speaker_index = i
            break

    if first_known_speaker_index == -1:
        return None

    first_known_word = all_words[first_known_speaker_index]
    current_segment_speaker = get_speaker_for_timestamp(first_known_word['start'])
    initial_text = " ".join(word['word'] for word in all_words[:first_known_speaker_index + 1])

    current_segment_text = initial_text.strip()
    current_segment_start = all_words[0]['start']
    current_segment_end = first_known_word['end']

    for i in range(first_known_speaker_index + 1, len(all_words)):
        word_info = all_words[i]
        word_speaker = get_speaker_for_timestamp(word_info['start'])

        if word_speaker == current_segment_speaker or word_speaker == "UNKNOWN":
            current_segment_text += " " + word_info['word']
            current_segment_end = word_info['end']
        else:
            final_transcript.append({
                'speaker': current_segment_speaker,
                'text': current_segment_text,
                'start': current_segment_start,
                'end': current_segment_end
            })

            current_segment_speaker = word_speaker
            current_segment_text = word_info['word']
            current_segment_start = word_info['start']
            current_segment_end = word_info['end']

    final_transcript.append({
        'speaker': current_segment_speaker,
        'text': current_segment_text,
        'start': current_segment_start,
        'end': current_segment_end
    })

    with open(txt_filename, 'w', encoding='utf-8') as f:
        for segment in final_transcript:
            start_time = str(timedelta(seconds=segment['start']))[:-3]
            end_time = str(timedelta(seconds=segment['end']))[:-3]
            line = f"[{start_time} --> {end_time}] {segment['speaker']}: {segment['text'].strip()}\n"
            f.write(line)

    limpiar_espacios_dobles(txt_filename, True)
    return txt_filename


# %%
def definir_hablantes_with_bar(
    audio_file: str,
    diarization_csv: str,
    whisper_model: str = "base",
    txt_filename: Optional[str] = None,
    mostrar_resultado: bool = False,
    logger_callback: Optional[Callable[[str], None]] = None
):
    """
    Transcribe an audio file with Whisper while displaying a duration-based progress bar.

    This function wraps ``_definir_hablantes_silent`` with ``duration_bar_with_process``
    to provide a visual time-based indicator derived from the audio duration.
    It forwards the diarization CSV and Whisper configuration to the underlying
    transcription routine and optionally logs status messages via a callback.

    Parameters
    ----------
    audio_file : str
        Path to the audio file to transcribe.
    diarization_csv : str
        Path to a CSV file containing diarization segments (e.g., speaker labels and
        start/end times) used by the underlying transcription routine.
    whisper_model : str, default="base"
        Name of the Whisper model to use (e.g., ``"tiny"``, ``"base"``, ``"small"``,
        ``"medium"``, ``"large"``), depending on the available installation and
        resources.
    txt_filename : str, optional
        Output text filename or path used by the underlying transcription routine.
        If not provided, a default output name may be chosen internally.
    mostrar_resultado : bool, default=False
        Whether the underlying routine should display or emit the final result
        (behavior depends on ``_definir_hablantes_silent``).
    logger_callback : callable, optional
        A callable that accepts a single string argument. If provided, status
        messages are routed through this callback instead of being printed.

    Returns
    -------
    str or None
        Path to the generated transcription file if available; otherwise ``None``.
        The exact return value depends on ``_definir_hablantes_silent``.

    Raises
    ------
    FileNotFoundError
        If ``audio_file`` does not exist.
    Exception
        Any exception raised by the underlying transcription routine or by the
        progress-bar runner is propagated.

    Notes
    -----
    - The progress bar total is estimated as ``1.50 × audio duration`` to account
    for typical transcription overhead. If transcription exceeds that estimate,
    the bar extends automatically until completion.
    - The transcription work executes in a background thread while the main thread
    updates the progress bar display.
    """
    _log(f"Starting transcription with Whisper... {act_time()}", logger_callback)

    _, result = duration_bar_with_process(
        media_file=audio_file,
        process=_definir_hablantes_silent,
        audio_file=audio_file,
        diarization_csv=diarization_csv,
        whisper_model=whisper_model,
        txt_filename=txt_filename,
        mostrar_resultado=mostrar_resultado,
        message="Transcribing audio",
        extra_factor=1.50  # Transcription can take 50% more than media duration
    )

    if result:
        _log(f"✅ Transcription saved to: {result}", logger_callback)
    return result


# %%
def limpiar_espacios_dobles(ruta_archivo, sobrescribir=True):
    """
    Remove duplicate and extra spaces from each line of a text file.

    This utility reads a text-based file line by line, collapses consecutive
    whitespace into single spaces within each line, and preserves the original
    line structure. The cleaned content is written either back to the original
    file or to a new file with a ``_limpio`` suffix.

    Parameters
    ----------
    ruta_archivo : str
        Path to the input text file (e.g., ``.txt``, ``.srt``, ``.csv``).
    sobrescribir : bool, default=True
        If ``True``, the original file is overwritten. If ``False``, a new file
        is created using the same base name with ``_limpio`` appended before the
        extension.

    Returns
    -------
    str
        Path to the file containing the cleaned text.

    Raises
    ------
    IOError
        If the input file cannot be read or the output file cannot be written.

    Notes
    -----
    - Leading and trailing whitespace on each line is removed before collapsing
    internal spaces.
    - Line breaks are preserved, so the number of lines in the output matches
    the input.
    - Only whitespace normalization is performed; no other characters are altered.

    Examples
    --------
    >>> limpiar_espacios_dobles("example.txt", sobrescribir=False)
    'example_limpio.txt'
    """
    with open(ruta_archivo, 'r', encoding='utf-8') as f:
        lineas = f.readlines()

    # Clean multiple spaces from each line
    lineas_limpias = [' '.join(line.strip().split()) + '\n' for line in lineas]

    # Build output path
    if sobrescribir:
        ruta_salida = ruta_archivo
    else:
        base, ext = os.path.splitext(ruta_archivo)
        ruta_salida = f"{base}_limpio{ext}"

    with open(ruta_salida, 'w', encoding='utf-8') as f:
        f.writelines(lineas_limpias)

    return ruta_salida

# %%
# ===================================== Extract Audio From Video ====================================='
# %%
def Set_All_Files(video_path):
    """
    Run the complete media-processing pipeline on a video file.

    This function orchestrates the full workflow required to turn a video into
    a speaker-labeled transcription. It extracts the audio track from the video,
    performs speaker diarization on the extracted audio, and then runs the
    transcription step that assigns text to the detected speakers.

    Parameters
    ----------
    video_path : str
        Path to the video file to be processed.

    Returns
    -------
    None
        This function does not return a value. All results are produced as files
        written to disk by the underlying pipeline steps.

    Raises
    ------
    FileNotFoundError
        If ``video_path`` does not exist.
    Exception
        Any exception raised by the underlying extraction, diarization, or
        transcription functions is propagated.

    Notes
    -----
    - The audio file is obtained from ``extract_audio_from_video`` and the WAV
    version (second element of the returned tuple) is used for downstream
    processing.
    - A CSV file is generated alongside the audio file to store diarization
    results and is then consumed by the transcription step.
    - The behavior and outputs of this function depend on the implementations
    of ``extract_audio_from_video``, ``diarize_audio_file``, and
    ``definir_hablantes``.
    """
    audio_files_path = extract_audio_from_video(video_path)
    audio_file = audio_files_path[1]
    csv_file = audio_file.rsplit('.', 1)[0]
    output_path_csv = f"{csv_file}.csv"
    diarize_audio_file(audio_file, transcript_subtitles, output_path_csv)
    definir_hablantes(audio_file, output_path_csv)


# %%
# ================================== Reusable function: main logic ==================================='
def process_file(
    input_file: str,
    whisper_model: str = "base",
    token: str | None = None,
    show_output: bool = False,
) -> None:
    """
    Process a single media file end-to-end: extraction (if needed), diarization, and transcription.

    Given an input path to either a video or audio file, this function executes a
    complete pipeline:

    - If the input is a supported video format, it extracts audio (WAV) using a
    progress bar.
    - It performs speaker diarization and saves the result as a CSV file next to
    the audio.
    - It transcribes the audio with Whisper (optionally showing the final text),
    using a progress bar.

    The function prints a completion summary and the total elapsed execution time.

    Parameters
    ----------
    input_file : str
        Path to the input media file. Supported inputs include common video formats
        (e.g., ``.mp4``, ``.avi``, ``.mov``, ``.mkv``, ``.flv``, ``.wmv``) and audio
        formats (``.wav``, ``.mp3``).
    whisper_model : str, default="base"
        Whisper model name to use for transcription (e.g., ``"tiny"``, ``"base"``,
        ``"small"``, ``"medium"``, ``"large"``), depending on what is installed and
        available on the system.
    token : str or None, default=None
        Hugging Face authentication token used for diarization. If not provided, the
        token is resolved from the ``HUGGINGFACE_TOKEN`` environment variable; if
        still missing, the function terminates the program.
    show_output : bool, default=False
        If ``True``, the transcription routine may display or emit the final result
        (behavior depends on the underlying implementation).

    Returns
    -------
    None
        This function does not return a value. It produces output files on disk and
        prints a run summary to standard output.

    Raises
    ------
    SystemExit
        Raised when required inputs are missing or invalid (e.g., token not found,
        file does not exist, unsupported extension). The function prints an error
        message before exiting.
    Exception
        Any exception raised by audio extraction, diarization, or transcription is
        propagated.

    Notes
    -----
    - The diarization CSV is written next to the audio file using the same base name
    with a ``.csv`` extension.
    - The transcription output is expected to be written to ``<base>.txt`` by the
    underlying transcription function.
    - This function suppresses Python warnings via ``warnings.filterwarnings("ignore")``.
    - Progress bars are provided by ``extract_audio_from_video_with_bar``,
    ``diarize_audio_file_with_bar``, and ``definir_hablantes_with_bar``.
    """
    # Start measuring total execution time
    script_start_time = time.time()

    import warnings
    warnings.filterwarnings("ignore")

    # Determinar el token a usar
    hf_token = token or os.getenv("HUGGINGFACE_TOKEN") or transcript_subtitles

    if not hf_token:
        print("ERROR: Hugging Face token not found.")
        print("Options:")
        print("  1. Use --token your_token")
        print("  2. Set environment variable: set HUGGINGFACE_TOKEN=your_token")
        sys.exit(1)

    # Verificar que el archivo exista
    if not os.path.exists(input_file):
        print(f"ERROR: The file '{input_file}' does not exist.")
        sys.exit(1)

    # Determinar si es video o audio
    file_ext = os.path.splitext(input_file)[1].lower()

    if file_ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv']:
        # Es un video - procesar todo
        print(f"Processing video: {input_file}")
        audio_files_path = extract_audio_from_video_with_bar(input_file)
        audio_file = audio_files_path[1]  # WAV
    elif file_ext in ['.wav', '.mp3']:
        # Es un archivo de audio - usar directamente
        print(f"Processing audio: {input_file}")
        audio_file = input_file
    else:
        print(f"ERROR: Unsupported file format: {file_ext}")
        print("Supported formats: .mp4, .avi, .mov, .mkv, .wav, .mp3")
        sys.exit(1)

    # Diarización con barra de progreso
    csv_file = audio_file.rsplit('.', 1)[0]
    output_path_csv = f"{csv_file}.csv"
    diarize_audio_file_with_bar(audio_file, hf_token, output_path_csv)

    # Transcripción con barra de progreso
    definir_hablantes_with_bar(
        audio_file,
        output_path_csv,
        whisper_model=whisper_model,
        mostrar_resultado=show_output
    )

    # Calcular tiempo total de ejecución
    script_end_time = time.time()
    total_elapsed = script_end_time - script_start_time
    hours = int(total_elapsed // 3600)
    minutes = int((total_elapsed % 3600) // 60)
    seconds = int(total_elapsed % 60)

    print("\n" + "="*60)
    print("PROCESS COMPLETED SUCCESSFULLY")
    print("="*60)
    print(f"Audio processed: {audio_file}")
    print(f"Diarization saved to: {output_path_csv}")
    print(f"Transcription TXT: {csv_file}.txt")
    #print(f"Subtitles SRT: {csv_file}.srt")
    print(f"\nTotal execution time: {hours:02d}:{minutes:02d}:{seconds:02d} (HH:MM:SS)")


# %%
# ======================================== Jupyter detection =========================================
def running_in_jupyter() -> bool:
    """
    Detect whether the current Python process is running inside a Jupyter environment.

    This helper inspects the process invocation arguments to determine if the
    interpreter was launched by IPython/Jupyter (via ``ipykernel_launcher``),
    which is a common indicator of execution inside a notebook.

    Returns
    -------
    bool
        ``True`` if the code appears to be running in a Jupyter notebook,
        ``False`` otherwise.

    Notes
    -----
    - The detection is heuristic and based on ``sys.argv[0]`` containing
    ``"ipykernel_launcher"``.
    - This method works for standard Jupyter and IPython kernels but may not
    cover all possible interactive environments.
    """
    return "ipykernel_launcher" in sys.argv[0]


# %%
# ================================== Classic CLI (for CMD/Terminal) ==================================
def cli_main(argv: list[str] | None = None) -> None:
    """
    Entry point for the command-line interface.

    This function defines and parses the CLI arguments, then dispatches execution
    to ``process_file`` using the resolved options. It mirrors the behavior of a
    traditional ``if __name__ == "__main__"`` block while remaining callable from
    other Python code.

    Parameters
    ----------
    argv : list of str or None, default=None
        List of command-line arguments to parse. If ``None``, the arguments are
        taken from ``sys.argv`` as usual.

    Returns
    -------
    None
        This function does not return a value; it executes the media-processing
        pipeline and exits when finished.

    Raises
    ------
    SystemExit
        Raised by ``argparse`` when invalid arguments are supplied or when the help
        message is requested.

    Notes
    -----
    - Supported arguments include the input file path, Whisper model selection,
    Hugging Face token, and a flag to display the transcription in the console.
    - The actual processing logic is implemented in ``process_file``.
    """
    import argparse

    # Nombre del script para mensajes de ayuda
    script_name = os.path.basename(sys.argv[0])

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
        """
    )

    parser.add_argument(
        "input_file",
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
        help="Hugging Face token (if not provided, uses HUGGINGFACE_TOKEN environment variable or hardcoded value)"
    )

    parser.add_argument(
        "--show-output",
        action="store_true",
        help="Display transcription in console in addition to saving it"
    )

    # Aquí se comporta EXACTAMENTE como antes
    args = parser.parse_args(argv)

    # Llamamos a la lógica principal
    process_file(
        input_file=args.input_file,
        whisper_model=args.whisper_model,
        token=args.token,
        show_output=args.show_output,
    )


# %%
# ================================= Actual entry point of the script =================================
if __name__ == "__main__" and not running_in_jupyter():
    """
    Execute the CLI entry point when the module is run as a script.

    This guard ensures that ``cli_main`` is invoked only when the file is executed
    directly (i.e., not imported as a module) and not when running inside a Jupyter
    environment. This allows the same file to be used both as a command-line tool
    and as an importable library without triggering the CLI in notebooks.

    Notes
    -----
    - ``__name__ == "__main__"`` restricts execution to direct script runs.
    - ``running_in_jupyter()`` prevents accidental CLI execution inside Jupyter
    or IPython-based environments.
    """
    cli_main()

