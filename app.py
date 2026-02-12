#!/usr/bin/env python
# coding: utf-8

# %%======================================== DOCSTRING & METADATA ========================================
# %%
# ==========================================================================================
# Author       : Elbert Villarreal (evillarrea@infinite.com)
# File Name    : app.py
# Project      : Audio-to-Minutes
# Module       : Web Application (Flask)
# DataSet      : Audio / Video files (user-provided)
# Location     : C:\Users\evillarreal\OneDrive - Infinite Computer Solutions (India) Limited\Documents\08 GitHub\meeting-minutes-app\app.py
# Create Date  : 2026-01-14
# Description  :
#     Flask-based web interface for the Audio-to-Minutes application.
#     This module exposes the media transcription pipeline through a browser-
#     accessible UI and REST endpoints. It provides:
#
#       - File upload and validation for audio/video inputs
#       - Hugging Face and Ollama token management
#       - Asynchronous execution of the processing pipeline
#       - Real-time log streaming via Server-Sent Events (SSE)
#       - Secure download of generated artifacts (audio, CSV, transcripts,
#         AI-generated meeting minutes)
#       - Processing status and result inspection endpoints
#
#     This file represents the Web Presentation and Controller layers of the
#     system. All core processing logic is delegated to FlaskAudioProcessor
#     and the Audio-to-Minutes backend engine.
#
# ------------------------------------------------------------------------------------------
# Change Log
# 2026-01-14   :
#              Initial version. Implemented Flask web server with upload
#              handling, background processing, SSE-based log streaming,
#              token validation, and result download endpoints.
# ==========================================================================================

# %%
"""
Flask-based web interface for the Audio-to-Minutes application.

This module provides a web server that exposes the Audio-to-Minutes processing
pipeline through a RESTful and event-driven interface. It acts as the
presentation and orchestration layer for browser-based users, offering a
workflow comparable to the Tkinter GUI but accessible via HTTP.

Core responsibilities
---------------------
The module is responsible for:

- Exposing a web UI for uploading audio and video files.
- Validating user-provided configuration (Hugging Face and Ollama tokens).
- Managing single-job execution using a global processing lock.
- Launching the transcription pipeline asynchronously in background threads.
- Streaming real-time logs to the frontend using Server-Sent Events (SSE).
- Serving generated artifacts (audio, CSV, transcripts, AI-generated minutes)
  for download.
- Reporting processing status and last-run results to the client.

Architecture
------------
This file represents the **Web Presentation and Controller layer** of the
system. It does not implement media processing logic directly; instead, it
delegates all core functionality to service components such as
``FlaskAudioProcessor`` and the underlying Audio-to-Minutes engine.

Long-running operations are executed in background threads to avoid blocking
HTTP requests, while progress and status updates are communicated through a
thread-safe queue.

Execution model
---------------
- Only one processing job is allowed at a time (MVP constraint).
- The application supports both audio-only and video inputs.
- Optional AI-based meeting minutes generation is supported via Ollama.
- When run as a script, the module starts a local development server and
  automatically opens the web interface in the default browser.

Intended usage
--------------
This module is intended to be executed directly as a standalone web
application:

    python app.py

It is not designed to be imported as a library module.

Dependencies
------------
Key dependencies include:

- Flask (web framework)
- threading and queue (concurrency and log streaming)
- FlaskAudioProcessor (processing wrapper)
- atm_gui utilities (token management and AI minutes generation)

All heavy processing dependencies (Whisper, PyAnnote, FFmpeg) are encapsulated
within the processing layer and are not managed directly by this module.
"""
# %%
# ======================================== IMPORTS & GLOBALS =========================================
import os
import sys
import time
import json
import queue
import threading
from datetime import datetime
import time
import atexit
from apscheduler.schedulers.background import BackgroundScheduler
from pathlib import Path
from flask import Flask, Blueprint, render_template, request, jsonify, Response, send_file, url_for, redirect, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer

# Import our processor wrapper
from flask_processor import FlaskAudioProcessor
from models import db, User, Job
import shutil
from i18n_manager import i18n

# Import token management functions from core_logic (decoupled from GUI)
from core_logic import load_token_from_env, load_ollama_token_from_env, save_tokens_to_env

# %%
# ===================================== FLASK APP CONFIGURATION ======================================
# %%
app = Flask(__name__)
app.config['SECRET_KEY'] = 'audio-to-minutes-secret-key-change-in-production'
app.config['UPLOAD_FOLDER'] = 'uploads'
#app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024 * 1024 # 5GB max file size
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Mail Configuration (Read from .env)
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER', app.config['MAIL_USERNAME'])

# Initialize extensions
db.init_app(app)
mail = Mail(app)
i18n.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Token Serializer for Password Reset
serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'])

# Create DB tables
with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Global processor instance (one process at a time for MVP)
processor = None
processing_lock = threading.Lock()

# Log queue for Server-Sent Events
log_queue = queue.Queue()

# Boot time for uptime tracking
boot_time = datetime.now()

# API Blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')

# %%
# ========================================= HELPER FUNCTIONS =========================================
# %%
def send_email(to, subject, template):
    """Send email in a background thread to avoid blocking the UI."""
    msg = Message(
        subject,
        recipients=[to],
        html=template,
        sender=app.config['MAIL_DEFAULT_SENDER']
    )
    
    # Threading is needed because SMTP can be slow
    def _send_async(app, msg):
        with app.app_context():
            try:
                mail.send(msg)
            except Exception as e:
                print(f"Error sending email: {e}")

    threading.Thread(target=_send_async, args=(app, msg)).start()

def cleanup_uploads(upload_folder: str, max_age_hours: int = 6): # EVZ TIME INTERVAL {Max age of files in hours}
    """
    Remove files from the upload directory that exceed a specified age.

    This function iterates through all files in the designated upload folder and
    deletes those whose last modification time is older than the provided
    threshold. It is intended to be run periodically by a background scheduler
    to prevent indefinite accumulation of temporary files.

    Parameters
    ----------
    upload_folder : str
        Path to the directory containing uploaded and generated files.
    max_age_hours : int, optional
        Retention period in hours. Files modified more than this many hours ago
        will be deleted (default is 6).

    Returns
    -------
    None

    Notes
    -----
    - The function uses `os.path.getmtime` to determine file age.
    - Errors encountered while removing a specific file (e.g., permission
      issues) are caught and printed to standard output to avoid interrupting
      the entire cleanup process.
    - This function does not remove directories, only files.

    Examples
    --------
    >>> cleanup_uploads("uploads", max_age_hours=24)
    """
    now = time.time()
    cutoff = now - (max_age_hours * 3600)

    if not os.path.exists(upload_folder):
        return

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting cleanup of files older than {max_age_hours} hours...")

    count = 0
    for filename in os.listdir(upload_folder):
        file_path = os.path.join(upload_folder, filename)
        
        # Skip if it's not a file (e.g., .gitkeep or subdirectories)
        if not os.path.isfile(file_path):
            continue

        try:
            # Check modification time
            if os.path.getmtime(file_path) < cutoff:
                os.remove(file_path)
                count += 1
                # print(f"Deleted old file: {filename}")
        except Exception as e:
            print(f"Error deleting {filename}: {e}")

    if count > 0:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Cleanup complete. Removed {count} files.")
    else:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Cleanup complete. No old files found.")

# Initialize APScheduler
scheduler = BackgroundScheduler()
scheduler.add_job(func=cleanup_uploads, args=[app.config['UPLOAD_FOLDER']], trigger="interval", hours=6) # EVZ TIME INTERVAL {Frequency of cleanup task}
scheduler.start()

# Shut down the scheduler when exiting the app
atexit.register(lambda: scheduler.shutdown())

def allowed_file(filename):
    """
    Check whether a filename has a supported audio or video extension.

    This helper validates a filename by inspecting its extension and comparing it
    against a predefined set of allowed media formats, covering both common video
    and audio types used by the transcription pipeline.

    Parameters
    ----------
    filename : str
        Name of the file to validate. The function inspects the substring after the
        last dot to determine the file extension.

    Returns
    -------
    bool
        ``True`` if the filename has an allowed extension, ``False`` otherwise.

    Notes
    -----
    - The check is case-insensitive.
    - Only the filename string is evaluated; the function does not verify whether
    the file actually exists on disk.
    """
    ALLOWED_EXTENSIONS = {
        'mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm',  # Videos
        'wav', 'mp3', 'ogg', 'flac', 'm4a'  # Audio
    }
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# %%
def validate_hf_token(token):
    """
    Validate the format of a Hugging Face authentication token.

    This helper performs a series of lightweight checks to determine whether a
    provided token string appears to be a valid Hugging Face access token. The
    validation is purely syntactic and does not contact any external service.

    Parameters
    ----------
    token : str
        Hugging Face token string to validate.

    Returns
    -------
    tuple[bool, str]
        A 2-tuple ``(is_valid, message)`` where ``is_valid`` indicates whether the
        token passed all format checks, and ``message`` provides a short explanation
        of the result.

    Notes
    -----
    - The token must be non-empty and not equal to a placeholder value such as
    ``"insert_token_here"``.
    - Valid tokens are expected to start with the ``"hf_"`` prefix and to have a
    minimum length to reduce the likelihood of invalid or truncated values.
    - This function does not verify the token against Hugging Face servers; it only
    checks the local string format.
    """
    if not token or not token.strip():
        return False, "Empty token"

    token = token.strip()

    if token == 'insert_token_here':
        return False, "Example token not valid"

    if not token.startswith('hf_'):
        return False, "HF token must start with 'hf_'"

    if len(token) < 20:
        return False, "HF token too short"

    return True, "Valid token"

# %%
def validate_ollama_token(token):
    """
    Validate the format of an Ollama authentication token.

    This helper performs basic syntactic checks to determine whether a provided
    token string is plausibly valid for use with Ollama services. The validation
    is local and does not attempt to contact any remote API.

    Parameters
    ----------
    token : str
        Ollama token string to validate.

    Returns
    -------
    tuple[bool, str]
        A 2-tuple ``(is_valid, message)`` where ``is_valid`` indicates whether the
        token passed all format checks, and ``message`` describes the validation
        outcome.

    Notes
    -----
    - The token must be non-empty and contain at least a minimal number of
    characters to avoid obviously invalid values.
    - This function only validates the token format and does not verify whether
    the token is actually authorized or active.
    """
    if not token or not token.strip():
        return False, "Empty token"

    token = token.strip()

    if len(token) < 10:
        return False, "Token too short"

    return True, "Valid token"

# %%
# ============================================== ROUTES ==============================================
# %%
@app.route('/set_language/<lang>')
def set_language(lang):
    if lang in i18n.supported_locales:
        session['locale'] = lang
    return redirect(request.referrer or url_for('index'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        if not email or not password:
            flash(i18n.t('flash_enter_credentials'))
            return render_template('login.html')

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash(i18n.t('flash_invalid_credentials'))

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not email.endswith('@infinite.com'):
            flash(i18n.t('flash_email_restricted'))
            return render_template('register.html')

        if password != confirm_password:
            flash(i18n.t('flash_passwords_mismatch'))
            return render_template('register.html')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash(i18n.t('flash_email_exists'))
            return redirect(url_for('login'))

        # Create new user
        new_user = User(email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        flash(i18n.t('flash_register_success'))
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()

        if user:
            token = serializer.dumps(email, salt='password-reset-salt')
            link = url_for('reset_password', token=token, _external=True)
            
            # Email Content
            html_content = f"""
            <h3>Password Reset Request</h3>
            <p>Click the link below to reset your password:</p>
            <p><a href="{link}">{link}</a></p>
            <p>If you did not request this, please ignore this email.</p>
            <p>This link expires in 30 minutes.</p>
            """
            
            send_email(email, "Password Reset - Audio To Minutes", html_content)
            flash(i18n.t('flash_reset_sent'), 'info')
        else:
            # Security: Don't reveal if user exists or not, but for internal app simple feedback is ok
            flash(i18n.t('flash_reset_sent_generic'), 'info')

    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    try:
        email = serializer.loads(token, salt='password-reset-salt', max_age=1800) # 30 mins
    except Exception:
        flash(i18n.t('flash_reset_invalid'), 'error')
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            flash(i18n.t('flash_passwords_mismatch'))
            return render_template('reset_password.html')

        user = User.query.filter_by(email=email).first()
        if user:
            user.set_password(password)
            db.session.commit()
            flash(i18n.t('flash_password_updated'), 'info')
            return redirect(url_for('login'))
        else:
            flash(i18n.t('flash_user_not_found'), 'error')
            return redirect(url_for('login'))

    return render_template('reset_password.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    """
    Render the main application page and preload stored API tokens.

    This route loads any previously saved Hugging Face and Ollama tokens from the
    database for the current user and injects them into the template
    context so they can be displayed or edited in the web interface.

    Returns
    -------
    flask.Response
        The rendered ``index.html`` page populated with the current token values.

    Notes
    -----
    - Tokens are now loaded from the User model (SQLite) instead of .env.
    """
    # Load tokens from current user's database record
    hf_token = current_user.hf_token
    ollama_token = current_user.ollama_token

    return render_template('index.html',
                         hf_token=hf_token,
                         ollama_token=ollama_token)

# %%
@api_bp.route('/validate-token', methods=['POST'])
@login_required
def validate_token():
    """
    Validate a submitted API token via an HTTP POST request.

    This route accepts a JSON payload specifying the token type (Hugging Face or
    Ollama) and the token value to validate. It applies the appropriate local
    validation routine and returns a JSON response indicating whether the token
    is syntactically valid along with a short status message.

    Returns
    -------
    flask.Response
        A JSON response with the following fields:

        - ``valid`` : bool  
        Indicates whether the token passed validation.
        - ``message`` : str  
        A short explanation of the validation result.

    Notes
    -----
    - The request body must be JSON and include a ``type`` field (``"hf"`` or
    ``"ollama"``) and a ``value`` field containing the token string.
    - Validation is performed locally using ``validate_hf_token`` or
    ``validate_ollama_token``; no external API calls are made.
    - An invalid or unknown token type results in ``valid=False`` with an
    appropriate error message.
    """
    data = request.get_json()
    token_type = data.get('type')
    token_value = data.get('value', '')

    if token_type == 'hf':
        is_valid, message = validate_hf_token(token_value)
    elif token_type == 'ollama':
        is_valid, message = validate_ollama_token(token_value)
    else:
        is_valid, message = False, "Invalid token type"

    return jsonify({
        'valid': is_valid,
        'message': message
    })

# %%
@api_bp.route('/upload', methods=['POST'])
@login_required
def upload_file():
    """
    Handle media file upload and start the processing pipeline asynchronously.

    This route validates an uploaded audio or video file, checks the required
    configuration (Hugging Face and optional Ollama tokens), persists tokens to
    the DATABASE (User model), and saves the file to disk. It then launches the processing
    workflow in a background thread to avoid blocking the web request, streaming
    log messages through a shared queue.

    Returns
    -------
    flask.Response
        A JSON response indicating whether processing was successfully started.
        On success, returns ``{"success": True, "message": "Processing started"}``.
        On failure, returns an error message with an appropriate HTTP status code.

    Raises
    ------
    None
        All errors are handled internally and reported via JSON responses.

    Notes
    -----
    - Only one file can be processed at a time; concurrent requests are rejected
    using a global processing lock.
    - Supported input formats include common video and audio extensions validated
    by ``allowed_file``.
    - Processing is executed in a background daemon thread, and progress or errors
    are communicated through ``log_queue``.
    - If enabled and properly configured, AI-based meeting minutes are generated
    using Ollama after transcription completes.
    - Final processing results are stored in ``app.config['LAST_RESULT']`` for
    subsequent download or inspection.
    """
    global processor

    # Check if already processing
    if processing_lock.locked():
        return jsonify({
            'success': False,
            'error': i18n.t('err_already_processing')
        }), 409

    # Validate file
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': i18n.t('err_no_file')
        }), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({
            'success': False,
            'error': i18n.t('err_no_file_selected')
        }), 400

    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': i18n.t('err_invalid_format')
        }), 400

    # Get configuration from form
    hf_token = request.form.get('hf_token', '').strip()
    ollama_token = request.form.get('ollama_token', '').strip()
    whisper_model = request.form.get('whisper_model', 'base')
    generate_minutes = request.form.get('generate_minutes') == 'true'
    ollama_model = request.form.get('ollama_model', 'qwen3-vl:235b')

    # Validate HF token (required)
    is_valid, msg = validate_hf_token(hf_token)
    if not is_valid:
        return jsonify({
            'success': False,
            'error': i18n.t('err_invalid_hf_token', msg)
        }), 400

    # Validate Ollama token if minutes generation is enabled
    if generate_minutes:
        if not ollama_token:
            generate_minutes = False
        else:
            is_valid, msg = validate_ollama_token(ollama_token)
            if not is_valid:
                generate_minutes = False

    # Save tokens to DATABASE for the current user
    try:
        current_user.hf_token = hf_token
        if ollama_token:
            current_user.ollama_token = ollama_token
        db.session.commit()
    except Exception as e:
        print(f"Warning: Could not save tokens to DB: {e}")

    # Save file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    original_filename = file.filename
    safe_filename = f"{timestamp}_{original_filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename)

    try:
        file.save(filepath)
    except Exception as e:
        return jsonify({
            'success': False,
            'error': i18n.t('err_file_save_error', str(e))
        }), 500

    # Clear log queue
    while not log_queue.empty():
        try:
            log_queue.get_nowait()
        except queue.Empty:
            break

    # Start processing in background thread
    user_email = current_user.email
    user_locale = i18n.get_locale()
    user_id = current_user.id

    def process_in_background(user_email, user_locale, user_id):
        global processor

        with processing_lock:
            # Create Job record
            with app.app_context():
                job = Job(
                    user_id=user_id,
                    original_filename=original_filename,
                    status='processing',
                    whisper_model=whisper_model
                )
                db.session.add(job)
                db.session.commit()
                job_id = job.id

            try:
                start_time_total = time.time()
                # Create processor instance
                processor = FlaskAudioProcessor(
                    hf_token=hf_token,
                    whisper_model=whisper_model,
                    log_callback=lambda msg: log_queue.put(msg),
                    locale=user_locale
                )

                # Log start
                log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_starting_process', user_locale)}")
                log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] User: {user_email}")
                log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] File: {original_filename}")
                log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] Whisper model: {whisper_model}")

                # Determine file type
                file_ext = os.path.splitext(filepath)[1].lower()

                if file_ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm']:
                    # Process video
                    result = processor.process_video(filepath)
                else:
                    # Process audio
                    result = processor.process_audio(filepath)

                # Generate minutes if requested
                if generate_minutes and ollama_token:
                    try:
                        log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_generating_minutes', user_locale)}")
                        from core_logic import generate_minutes_with_ollama

                        # Create a callback that adds timestamps
                        def minutes_log_callback(msg):
                            if not msg.startswith('['):
                                msg = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
                            log_queue.put(msg)

                        minuta_file = generate_minutes_with_ollama(
                            transcript_file=result['txt_file'],
                            ollama_token=ollama_token,
                            model=ollama_model,
                            log_callback=minutes_log_callback
                        )

                        result['minuta_file'] = minuta_file
                        log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_minutes_generated', user_locale, os.path.basename(minuta_file))}")
                    except Exception as e:
                        log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_minutes_error', user_locale, str(e))}")

                # Success message
                end_time_total = time.time()
                duration = end_time_total - start_time_total
                log_queue.put("=" * 50)
                log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_process_completed', user_locale, duration)}")
                log_queue.put("=" * 50)
                log_queue.put(f"Results saved in: {os.path.dirname(result['txt_file'])}")

                # Signal completion
                log_queue.put("__PROCESSING_COMPLETE__")

                # Store result for download links
                result['original_filename'] = original_filename
                app.config['LAST_RESULT'] = result

                # Update Job as completed
                with app.app_context():
                    job = db.session.get(Job, job_id)
                    if job:
                        job.status = 'completed'
                        job.completed_at = datetime.utcnow()
                        result_filenames = [os.path.basename(v) for k, v in result.items() if k.endswith('_file') and isinstance(v, str)]
                        job.result_files = json.dumps(result_filenames)
                        db.session.commit()

            except Exception as e:
                error_msg = f"ERROR: {str(e)}"
                log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {error_msg}")
                log_queue.put("__PROCESSING_ERROR__")
                import traceback
                traceback.print_exc()

                # Update Job as failed
                with app.app_context():
                    job = db.session.get(Job, job_id)
                    if job:
                        job.status = 'failed'
                        job.completed_at = datetime.utcnow()
                        job.error_message = str(e)
                        db.session.commit()
            finally:
                processor = None

    # Start background thread
    thread = threading.Thread(target=process_in_background, args=(user_email, user_locale, user_id), daemon=True)
    thread.start()

    return jsonify({
        'success': True,
        'message': 'Processing started'
    })

# %%
@api_bp.route('/logs')
@login_required
def stream_logs():
    """
    Stream processing logs to the client using Server-Sent Events (SSE).

    This route exposes a long-lived HTTP endpoint that continuously emits log
    messages produced by the background processing pipeline. Messages are read
    from a shared queue and sent to the client as SSE events, allowing real-time
    log updates in the web interface.

    Returns
    -------
    flask.Response
        A streaming response with ``text/event-stream`` MIME type that emits JSON
        payloads representing log messages, completion signals, or keepalive events.

    Notes
    -----
    - Log messages are pulled from ``log_queue`` with a timeout to avoid blocking.
    - Special control messages (``__PROCESSING_COMPLETE__`` and
    ``__PROCESSING_ERROR__``) signal the end of the stream.
    - Keepalive events are sent periodically when no log messages are available
    to prevent the client connection from timing out.
    - Each SSE payload is a JSON object with a ``type`` field indicating the
    message category (``log``, ``complete``, ``error``, or ``keepalive``).
    """
    def generate():
        while True:
            try:
                # Wait for log message (with timeout)
                msg = log_queue.get(timeout=30)

                # Check for completion signals
                if msg == "__PROCESSING_COMPLETE__":
                    yield f"data: {json.dumps({'type': 'complete'})}\n\n"
                    break
                elif msg == "__PROCESSING_ERROR__":
                    yield f"data: {json.dumps({'type': 'error'})}\n\n"
                    break
                else:
                    # Send log message
                    yield f"data: {json.dumps({'type': 'log', 'message': msg})}\n\n"

            except queue.Empty:
                # Send keepalive
                yield f"data: {json.dumps({'type': 'keepalive'})}\n\n"

    return Response(generate(), mimetype='text/event-stream')

# %%
@api_bp.route('/download/<filename>')
@login_required
def download_file(filename):
    """
    Send a processed result file to the client for download.

    This route serves files generated by the processing pipeline from the
    configured uploads directory. It validates that the requested file exists
    within the allowed folder and returns it as an attachment.

    Parameters
    ----------
    filename : str
        Name of the file to download. The file is expected to reside in the
        application's uploads directory.

    Returns
    -------
    flask.Response
        A file download response if the file exists, or a JSON error response
        with an appropriate HTTP status code otherwise.

    Notes
    -----
    - For security reasons, only files located in ``app.config['UPLOAD_FOLDER']``
    are eligible for download.
    - The file is sent with ``as_attachment=True`` to force a download in the
    client’s browser.
    """
    try:
        # Security: only allow files in uploads folder
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

        if not os.path.exists(filepath):
            return jsonify({'error': i18n.t('err_file_not_found')}), 404

        return send_file(filepath, as_attachment=True)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# %%
@api_bp.route('/results')
@login_required
def get_results():
    """
    Retrieve metadata and download links for the most recent processing results.

    This route returns a structured summary of the latest successfully processed
    media file, including all generated artifacts (audio extracts, diarization
    output, transcription, and optional AI-generated minutes). Each artifact is
    exposed with a human-readable label and a download URL.

    Returns
    -------
    flask.Response
        A JSON response containing either:

        - ``success=False`` with an error message if no results are available, or
        - ``success=True`` with a list of result files and their corresponding
        download links.

    Notes
    -----
    - Result metadata is read from ``app.config['LAST_RESULT']``, which is populated
    upon successful completion of the processing pipeline.
    - Only files present in the result dictionary are included in the response.
    - Download URLs are generated using the ``download_file`` route.
    - This endpoint does not perform any processing; it only exposes the outputs
    of the most recent run.
    """
    result = app.config.get('LAST_RESULT')

    if not result:
        return jsonify({'success': False, 'error': i18n.t('err_no_results')})

    # Generate download links
    files = []

    if 'mp3_file' in result:
        files.append({
            'name': os.path.basename(result['mp3_file']),
            'type': 'MP3 Audio',
            'url': url_for('api.download_file', filename=os.path.basename(result['mp3_file']))
        })

    if 'wav_file' in result:
        files.append({
            'name': os.path.basename(result['wav_file']),
            'type': 'WAV Audio',
            'url': url_for('api.download_file', filename=os.path.basename(result['wav_file']))
        })

    if 'csv_file' in result:
        files.append({
            'name': os.path.basename(result['csv_file']),
            'type': 'Diarization CSV',
            'url': url_for('api.download_file', filename=os.path.basename(result['csv_file']))
        })

    if 'txt_file' in result:
        files.append({
            'name': os.path.basename(result['txt_file']),
            'type': 'Transcription TXT',
            'url': url_for('api.download_file', filename=os.path.basename(result['txt_file']))
        })

    if 'minuta_file' in result:
        files.append({
            'name': os.path.basename(result['minuta_file']),
            'type': 'AI Minutes',
            'url': url_for('api.download_file', filename=os.path.basename(result['minuta_file']))
        })

    return jsonify({
        'success': True,
        'files': files
    })

# %%
@api_bp.route('/status')
@login_required
def get_status():
    """
    Return the current server status including uptime.

    Returns
    -------
    flask.Response
        A JSON response with server status and uptime.
    """
    return jsonify({
        'status': 'online',
        'server_time': datetime.now().isoformat(),
        'uptime_since': boot_time.strftime('%Y-%m-%d %H:%M:%S')
    })

# %%
# ========================================= NEW API ENDPOINTS ==========================================
# %%

def _check_database():
    """Check if the database is accessible."""
    try:
        db.session.execute(db.text('SELECT 1'))
        return True
    except Exception:
        return False

def _check_uploads_folder():
    """Check if the uploads folder exists and is writable."""
    folder = app.config['UPLOAD_FOLDER']
    return os.path.isdir(folder) and os.access(folder, os.W_OK)

def _check_ffmpeg():
    """Check if ffmpeg is available."""
    try:
        return (shutil.which('ffmpeg') is not None or
                os.path.exists('codecs/ffmpeg_windows/ffmpeg-master-latest-win64-gpl-shared/bin/ffmpeg.exe'))
    except Exception:
        return False

@api_bp.route('/health')
def health_check():
    """
    Health check endpoint that verifies critical dependencies.

    Returns HTTP 200 if all services are healthy, HTTP 503 if any service
    is down. Does not require authentication.
    """
    services = {
        'database': _check_database(),
        'uploads_folder': _check_uploads_folder(),
        'ffmpeg': _check_ffmpeg()
    }
    is_ok = all(services.values())
    status_code = 200 if is_ok else 503
    return jsonify({
        'status': 'ok' if is_ok else 'critical',
        'services': services
    }), status_code

@api_bp.route('/config')
@login_required
def get_config():
    """
    Return available configuration options for the application.
    """
    return jsonify({
        'success': True,
        'data': {
            'whisper_models': ['tiny', 'base', 'small', 'medium', 'large'],
            'ollama_models': ['qwen3-vl:235b', 'gpt-oss:120b', 'llama3.2:90b', 'mistral-large:123b'],
            'supported_formats': ['mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm', 'wav', 'mp3', 'ogg', 'flac', 'm4a'],
            'max_file_size_gb': 5
        }
    })

def _mask_token(token):
    """Mask a token for safe display, e.g. 'hf_abc...xyz'."""
    if not token or len(token) < 8:
        return ''
    return token[:6] + '...' + token[-3:]

@api_bp.route('/user/tokens')
@login_required
def get_user_tokens():
    """
    Return the current user's stored tokens (masked for security).
    """
    return jsonify({
        'success': True,
        'data': {
            'hf_token': _mask_token(current_user.hf_token),
            'ollama_token': _mask_token(current_user.ollama_token),
            'hf_token_set': bool(current_user.hf_token),
            'ollama_token_set': bool(current_user.ollama_token)
        }
    })

@api_bp.route('/user/tokens', methods=['PUT'])
@login_required
def update_user_tokens():
    """
    Update the current user's API tokens.

    Accepts JSON body with optional 'hf_token' and/or 'ollama_token' fields.
    """
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'ERR_NO_DATA', 'message': 'No data provided'}}), 400

    if 'hf_token' in data:
        current_user.hf_token = data['hf_token']
    if 'ollama_token' in data:
        current_user.ollama_token = data['ollama_token']

    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'Tokens updated'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': {'code': 'ERR_DB', 'message': str(e)}}), 500

@api_bp.route('/files/<filename>', methods=['DELETE'])
@login_required
def delete_file(filename):
    """
    Delete a specific result file from the uploads folder.
    """
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    if not os.path.exists(filepath):
        return jsonify({'success': False, 'error': {'code': 'ERR_FILE_NOT_FOUND', 'message': i18n.t('err_file_not_found')}}), 404

    try:
        os.remove(filepath)
        return jsonify({'success': True, 'message': f'File {filename} deleted'})
    except Exception as e:
        return jsonify({'success': False, 'error': {'code': 'ERR_DELETE', 'message': str(e)}}), 500

@api_bp.route('/history')
@login_required
def get_history():
    """
    Return the processing history for the current user.
    """
    jobs = Job.query.filter_by(user_id=current_user.id).order_by(Job.created_at.desc()).all()
    history = []
    for job in jobs:
        history.append({
            'id': job.id,
            'original_filename': job.original_filename,
            'status': job.status,
            'whisper_model': job.whisper_model,
            'created_at': job.created_at.isoformat() if job.created_at else None,
            'completed_at': job.completed_at.isoformat() if job.completed_at else None,
            'result_files': json.loads(job.result_files) if job.result_files else [],
            'error_message': job.error_message
        })
    return jsonify({
        'success': True,
        'data': history
    })

# Register the API Blueprint
app.register_blueprint(api_bp)

# %%
# =============================================== MAIN ===============================================
# %%
if __name__ == '__main__':
    print("=" * 60)
    print("Audio To Minutes Web Interface")
    print("=" * 60)
    print(f"Starting server at http://localhost:5000")
    print("Press Ctrl+C to stop")
    print("=" * 60)

    # Open browser automatically
    import webbrowser
    threading.Timer(1.5, lambda: webbrowser.open('http://localhost:5000')).start()

    # Run Flask app
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False, threaded=True)

