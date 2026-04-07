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
import re
import sys
import time
import json
import queue
import threading
from datetime import datetime, UTC
import time
import atexit
from apscheduler.schedulers.background import BackgroundScheduler
from pathlib import Path
from flask import Flask, Blueprint, render_template, request, jsonify, Response, send_file, url_for, redirect, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
from flask_restx import Api, Resource, fields, Namespace

# Import our processor wrapper
from flask_processor import FlaskAudioProcessor
from models import db, User, Job
import shutil
from i18n_manager import i18n

# Import token management functions from core_logic (decoupled from GUI)
from core_logic import load_token_from_env, load_ollama_token_from_env, save_tokens_to_env

## Graph API email (replaces Flask-Mail for Office365 tenants)
from email_graph import send_email_graph as _graph_send

# %%
# ===================================== PANDOC INITIALIZATION ========================================
# In Docker (Ubuntu): pandoc is installed via apt-get in the Dockerfile — get_pandoc_version() succeeds,
# no download occurs.
# In Windows dev (no system pandoc): download_pandoc() fetches the binary once to %LOCALAPPDATA%\pypandoc\
# and reuses it on every subsequent startup. App starts normally even if this fails.
try:
    import pypandoc
    pypandoc.get_pandoc_version()
except OSError:
    try:
        pypandoc.download_pandoc()
        print(f"[startup] Pandoc downloaded successfully: v{pypandoc.get_pandoc_version()}")
    except Exception as e:
        print(f"[startup] Warning: Pandoc unavailable — RTF output will be skipped. ({e})")
except Exception:
    pass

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

# Global processor semaphore (allows multiple processes at a time)
MAX_CONCURRENT_PROCESSES = 2
processing_semaphore = threading.Semaphore(MAX_CONCURRENT_PROCESSES)

# Counter for total jobs currently in the system (running + waiting for semaphore)
_jobs_in_system = 0
_jobs_in_system_lock = threading.Lock()

def _increment_jobs():
    with _jobs_in_system_lock:
        global _jobs_in_system
        _jobs_in_system += 1
        return _jobs_in_system

def _decrement_jobs():
    with _jobs_in_system_lock:
        global _jobs_in_system
        _jobs_in_system = max(0, _jobs_in_system - 1)

# Log queues per user for Server-Sent Events
# Key: user_id, Value: queue.Queue
user_log_queues = {}
log_queues_lock = threading.Lock()

def get_user_log_queue(user_id):
    with log_queues_lock:
        if user_id not in user_log_queues:
            user_log_queues[user_id] = queue.Queue()
        return user_log_queues[user_id]

# Boot time for uptime tracking
boot_time = datetime.now()

# Initialize Flask-RESTX API with Swagger documentation
api = Api(app, version='1.0', title='Audio-to-Minutes API',
    description='REST API for audio/video transcription with speaker diarization',
    doc='/swagger',
    prefix='/api'
)

# Create API namespaces
ns_health = api.namespace('', description='Health & Monitoring')
ns_auth = api.namespace('', description='Authentication')
ns_processing = api.namespace('', description='Processing')
ns_files = api.namespace('', description='Files')

# Keep api_bp for backward compatibility with existing decorators
api_bp = Blueprint('api', __name__, url_prefix='/api')

# %%
# ========================================= HELPER FUNCTIONS =========================================
# %%
def send_email(to, subject, template, cc=None, attachments=None):
    """Send email via Microsoft Graph API in a background thread.

    Args:
        to: Primary recipient email (string).
        subject: Email subject.
        template: HTML body.
        cc: Optional list of additional recipient emails.
        attachments: Optional list of (display_filename, file_path) tuples to attach.
    """
    def _send_async():
        try:
            _graph_send(
                to=to,
                subject=subject,
                html_body=template,
                cc=cc or [],
                attachments=attachments or [],
            )
        except Exception as e:
            print(f"Error sending email via Graph API: {e}")

    threading.Thread(target=_send_async, daemon=True).start()

def cleanup_uploads(upload_folder: str, max_age_hours: int = 6): # EVZ TIME INTERVAL {Max age of files in hours}
    """
    Remove files and subdirectories from the upload directory that exceed a specified age.
    """
    now = time.time()
    cutoff = now - (max_age_hours * 3600)

    if not os.path.exists(upload_folder):
        return

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting cleanup of files older than {max_age_hours} hours...")

    count = 0
    # Walk through the directory tree
    for root, dirs, files in os.walk(upload_folder, topdown=False):
        for filename in files:
            file_path = os.path.join(root, filename)
            try:
                # Check modification time
                if os.path.getmtime(file_path) < cutoff:
                    os.remove(file_path)
                    count += 1
            except Exception as e:
                print(f"Error deleting file {file_path}: {e}")
        
        # After cleaning files, remove empty directories (except the root upload folder)
        if root != upload_folder:
            try:
                if not os.listdir(root):
                    os.rmdir(root)
                    # print(f"Removed empty directory: {root}")
            except Exception as e:
                print(f"Error deleting directory {root}: {e}")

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
        'wav', 'mp3', 'ogg', 'flac', 'm4a',                 # Audio
        'docx', 'md', 'txt'                                  # Documents
    }
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


DOCUMENT_EXTENSIONS = {'docx', 'md', 'txt'}

EMAIL_MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024  # 20 MB


def _get_result_file_type(filename: str) -> str:
    fn = filename.lower()
    if '_resultado.mp3' in fn:
        return 'MP3 Audio'
    if '_resultado.wav' in fn:
        return 'WAV Audio'
    if fn.endswith('.csv'):
        return 'Diarization CSV'
    if '_raw.txt' in fn:
        return 'Raw Text'
    if fn.endswith('.docx'):
        return 'AI Minutes DOCX'
    if '_minuta.txt' in fn:
        return 'AI Minutes'
    if fn.endswith('.txt'):
        return 'Transcription TXT'
    return 'File'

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
# ============================================ FLASK-RESTX ENDPOINTS =====================================
# %%

# Health Check Endpoint
@ns_health.route('/health')
class HealthCheck(Resource):
    def get(self):
        """Health check endpoint - Returns application status and metrics"""
        try:
            uptime_delta = datetime.now() - boot_time
            uptime_seconds = uptime_delta.total_seconds()
            hours = int(uptime_seconds // 3600)
            minutes = int((uptime_seconds % 3600) // 60)
            seconds = int(uptime_seconds % 60)
            uptime_formatted = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

            try:
                with app.app_context():
                    total_users = User.query.count()
                    total_jobs = Job.query.count()
                    pending_jobs = Job.query.filter_by(status='processing').count()
                    processing_jobs = Job.query.filter_by(status='processing').count()
                db_connected = True
            except:
                db_connected = False
                total_users = total_jobs = pending_jobs = processing_jobs = 0

            upload_path = app.config['UPLOAD_FOLDER']
            total_size = 0
            if os.path.exists(upload_path):
                for dirpath, dirnames, filenames in os.walk(upload_path):
                    for filename in filenames:
                        filepath = os.path.join(dirpath, filename)
                        try:
                            total_size += os.path.getsize(filepath)
                        except:
                            pass

            size_mb = round(total_size / (1024 * 1024), 2)
            active_jobs = MAX_CONCURRENT_PROCESSES - processing_semaphore._value
            queue_count = sum(q.qsize() for q in user_log_queues.values())

            return {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'uptime_seconds': round(uptime_seconds, 2),
                'uptime_formatted': uptime_formatted,
                'server': {
                    'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
                    'flask_version': __import__('flask').__version__,
                    'debug_mode': app.debug,
                    'threaded': True
                },
                'database': {
                    'connected': db_connected,
                    'total_users': total_users,
                    'total_jobs': total_jobs,
                    'pending_jobs': pending_jobs,
                    'processing_jobs': processing_jobs
                },
                'processing': {
                    'max_concurrent_processes': MAX_CONCURRENT_PROCESSES,
                    'active_jobs': active_jobs,
                    'queue_size': queue_count
                },
                'upload_folder': {
                    'path': os.path.abspath(upload_path),
                    'exists': os.path.exists(upload_path),
                    'size_mb': size_mb
                }
            }, 200
        except Exception as e:
            return {'status': 'unhealthy', 'error': str(e), 'timestamp': datetime.now().isoformat()}, 500

# App Info Endpoint
@ns_health.route('/info')
class AppInfo(Resource):
    def get(self):
        """Get application information and capabilities"""
        return {
            'name': 'Audio-to-Minutes',
            'version': '1.0.0',
            'description': 'Convert audio/video files into speaker-labeled transcriptions with optional AI-generated meeting minutes',
            'features': [
                'Audio extraction from video',
                'Speaker diarization',
                'Speech-to-text transcription',
                'AI-generated meeting minutes (via Ollama)',
                'Multi-user support with isolation',
                'Real-time log streaming',
                'File download and history'
            ],
            'supported_audio_formats': ['wav', 'mp3', 'ogg', 'flac', 'm4a'],
            'supported_video_formats': ['mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm'],
            'whisper_models': ['tiny', 'base', 'small', 'medium', 'large'],
            'max_file_size_gb': 5
        }, 200

# Validate Token Endpoint
@ns_auth.route('/validate-token')
class ValidateToken(Resource):
    @login_required
    def post(self):
        """Validate Hugging Face or Ollama API token"""
        data = request.get_json()
        token_type = data.get('type')
        token_value = data.get('value', '')

        if token_type == 'hf':
            is_valid, message = validate_hf_token(token_value)
        elif token_type == 'ollama':
            is_valid, message = validate_ollama_token(token_value)
        else:
            is_valid, message = False, "Invalid token type"

        return {'valid': is_valid, 'message': message}, 200

# Upload File Endpoint
@ns_processing.route('/upload')
class UploadFile(Resource):
    @login_required
    def post(self):
        """Upload audio/video file for processing"""
        if 'file' not in request.files:
            return {'success': False, 'error': i18n.t('err_no_file')}, 400

        file = request.files['file']

        if file.filename == '':
            return {'success': False, 'error': i18n.t('err_no_file_selected')}, 400

        if not allowed_file(file.filename):
            return {'success': False, 'error': i18n.t('err_invalid_format')}, 400

        file_ext_raw = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        is_document_mode = file_ext_raw in DOCUMENT_EXTENSIONS

        hf_token = request.form.get('hf_token', '').strip()
        ollama_token = request.form.get('ollama_token', '').strip()
        whisper_model = request.form.get('whisper_model', 'base')
        generate_minutes = True if is_document_mode else (request.form.get('generate_minutes') == 'true')
        ollama_model = request.form.get('ollama_model', 'qwen3-vl:235b')
        template_library = request.form.get('template_library', '').strip()
        try:
            additional_emails = json.loads(request.form.get('additional_emails', '[]'))
            additional_emails = [e.strip() for e in additional_emails if isinstance(e, str) and e.strip()]
        except (ValueError, TypeError):
            additional_emails = []

        # HF token only required for media processing
        if not is_document_mode:
            is_valid, msg = validate_hf_token(hf_token)
            if not is_valid:
                return {'success': False, 'error': i18n.t('err_invalid_hf_token', msg)}, 400

        try:
            if hf_token:
                current_user.hf_token = hf_token
            if ollama_token:
                current_user.ollama_token = ollama_token
            db.session.commit()
        except Exception as e:
            print(f"Warning: Could not save tokens to DB: {e}")

        username = current_user.email.split('@')[0]
        user_folder = os.path.join(app.config['UPLOAD_FOLDER'], username)
        os.makedirs(user_folder, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_filename = file.filename
        safe_filename = f"{username}_{timestamp}_{original_filename}"
        filepath = os.path.join(user_folder, safe_filename)

        try:
            file.save(filepath)
        except Exception as e:
            return {'success': False, 'error': i18n.t('err_file_save_error', str(e))}, 500

        # Resolve minutes template: custom upload > library selection > none
        minutes_template_path = None
        template_file = request.files.get('minutes_template')
        if template_file and template_file.filename:
            template_ext = os.path.splitext(template_file.filename)[1].lower()
            if template_ext in ['.txt', '.md']:
                template_filename = f"{username}_{timestamp}_template{template_ext}"
                minutes_template_path = os.path.join(user_folder, template_filename)
                try:
                    template_file.save(minutes_template_path)
                except Exception:
                    minutes_template_path = None
        elif template_library:
            lib_path = os.path.join(TEMPLATE_DIR, template_library)
            if os.path.exists(lib_path):
                minutes_template_path = lib_path

        user_queue = get_user_log_queue(current_user.id)
        while not user_queue.empty():
            try:
                user_queue.get_nowait()
            except queue.Empty:
                break

        user_email = current_user.email
        user_locale = i18n.get_locale()
        user_id = current_user.id
        host_url = request.host_url.rstrip('/')

        # Determine queue position before incrementing the counter
        queue_position = _increment_jobs()

        def process_in_background(user_email, user_locale, user_id, filepath, original_filename, username, additional_emails, minutes_template_path, is_document_mode, host_url):
            try:
                with processing_semaphore:
                    with app.app_context():
                        job = Job(user_id=user_id, original_filename=original_filename, status='processing', whisper_model=whisper_model)
                        db.session.add(job)
                        db.session.commit()
                        job_id = job.id

                    user_queue = get_user_log_queue(user_id)

                    try:
                        start_time_total = time.time()
                        user_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_starting_process', user_locale)}")
                        user_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] User: {user_email}")
                        user_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] File: {original_filename}")

                        def minutes_log_callback(msg):
                            if not msg.startswith('['):
                                msg = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
                            user_queue.put(msg)

                        result = {}

                        if is_document_mode:
                            # Document pipeline: extract text -> Ollama -> DOCX
                            from core_logic import extract_text_from_document, generate_minutes_with_ollama, convert_minutes_to_docx
                            user_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] Processing document: {original_filename}")
                            raw_txt_path = extract_text_from_document(filepath, log_callback=minutes_log_callback)
                            result['raw_txt_file'] = raw_txt_path

                            user_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_generating_minutes', user_locale)}")
                            minuta_file = generate_minutes_with_ollama(
                                transcript_file=raw_txt_path,
                                ollama_token=ollama_token,
                                model=ollama_model,
                                log_callback=minutes_log_callback,
                                template_file=minutes_template_path
                            )
                            result['minuta_file'] = minuta_file

                            rtf_file = convert_minutes_to_docx(minuta_file, log_callback=minutes_log_callback)
                            if rtf_file:
                                result['minuta_docx_file'] = rtf_file

                        else:
                            # Media pipeline: transcribe -> optionally Ollama
                            processor = FlaskAudioProcessor(hf_token=hf_token, whisper_model=whisper_model, log_callback=lambda msg: user_queue.put(msg), locale=user_locale)
                            file_ext = os.path.splitext(filepath)[1].lower()
                            if file_ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm']:
                                result = processor.process_video(filepath)
                            else:
                                result = processor.process_audio(filepath)

                            if generate_minutes and ollama_token:
                                try:
                                    from core_logic import generate_minutes_with_ollama, convert_minutes_to_docx
                                    user_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_generating_minutes', user_locale)}")
                                    minuta_file = generate_minutes_with_ollama(
                                        transcript_file=result['txt_file'],
                                        ollama_token=ollama_token,
                                        model=ollama_model,
                                        log_callback=minutes_log_callback,
                                        template_file=minutes_template_path
                                    )
                                    result['minuta_file'] = minuta_file

                                    rtf_file = convert_minutes_to_docx(minuta_file, log_callback=minutes_log_callback)
                                    if rtf_file:
                                        result['minuta_docx_file'] = rtf_file
                                except Exception as e:
                                    user_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {i18n.t_raw('log_minutes_error', user_locale, str(e))}")

                        duration = time.time() - start_time_total
                        user_queue.put("__PROCESSING_COMPLETE__")

                        with app.app_context():
                            job = db.session.get(Job, job_id)
                            if job:
                                job.status = 'completed'
                                job.completed_at = datetime.now(UTC)
                                result_filenames = [os.path.basename(v) for k, v in result.items() if k.endswith('_file') and isinstance(v, str)]
                                job.result_files = json.dumps(result_filenames)
                                db.session.commit()

                        # Build attachment list for the completion email
                        email_attachments = []
                        for key in ('raw_txt_file', 'txt_file', 'minuta_file', 'minuta_docx_file'):
                            fpath = result.get(key)
                            if fpath and os.path.exists(fpath):
                                email_attachments.append((os.path.basename(fpath), fpath))

                        subject = i18n.t_raw('email_process_complete_subject', user_locale, filename=original_filename)

                        total_size = sum(os.path.getsize(p) for _, p in email_attachments if os.path.exists(p))
                        if total_size > EMAIL_MAX_ATTACHMENT_BYTES:
                            links_html = ''.join(
                                f'<li><a href="{host_url}/api/download/{name}">{name}</a></li>'
                                for name, _ in email_attachments
                            )
                            results_section = f'<p>Files available for download (total size exceeds 20 MB):</p><ul>{links_html}</ul>'
                            html_body = i18n.t_raw('email_process_complete_body', user_locale, filename=original_filename, results_section=results_section)
                            send_email(user_email, subject, html_body, cc=additional_emails)
                        else:
                            html_body = i18n.t_raw('email_process_complete_body', user_locale, filename=original_filename, results_section='')
                            send_email(user_email, subject, html_body, cc=additional_emails, attachments=email_attachments)

                    except Exception as e:
                        user_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] ERROR: {str(e)}")
                        user_queue.put("__PROCESSING_ERROR__")
                        with app.app_context():
                            job = db.session.get(Job, job_id)
                            if job:
                                job.status = 'failed'
                                job.completed_at = datetime.utcnow()
                                job.error_message = str(e)
                                db.session.commit()

                        failed_subject = i18n.t_raw('email_process_failed_subject', user_locale, filename=original_filename)
                        failed_body = i18n.t_raw('email_process_failed_body', user_locale, filename=original_filename, error=str(e))
                        send_email(user_email, failed_subject, failed_body, cc=additional_emails)
            finally:
                _decrement_jobs()

        thread = threading.Thread(target=process_in_background, args=(user_email, user_locale, user_id, filepath, original_filename, username, additional_emails, minutes_template_path, is_document_mode, host_url), daemon=True)
        thread.start()

        # Determine if job starts immediately or waits in queue
        slots_available = processing_semaphore._value
        if slots_available > 0:
            queue_info = i18n.t_raw('email_queue_immediate', user_locale)
        else:
            queue_info = i18n.t_raw('email_queue_waiting', user_locale, position=queue_position)

        # Notify user that processing has started
        start_subject = i18n.t_raw('email_process_started_subject', user_locale, filename=original_filename)
        start_body = i18n.t_raw('email_process_started_body', user_locale, filename=original_filename, queue_info=queue_info)
        send_email(user_email, start_subject, start_body, cc=additional_emails)

        return {'success': True, 'message': 'Processing started', 'queue_position': queue_position}, 200

# Stream Logs Endpoint
@ns_processing.route('/logs')
class StreamLogs(Resource):
    @login_required
    def get(self):
        """Stream processing logs via Server-Sent Events"""
        user_queue = get_user_log_queue(current_user.id)

        def generate():
            while True:
                try:
                    msg = user_queue.get(timeout=30)
                    if msg == "__PROCESSING_COMPLETE__":
                        yield f"data: {json.dumps({'type': 'complete'})}\n\n"
                        break
                    elif msg == "__PROCESSING_ERROR__":
                        yield f"data: {json.dumps({'type': 'error'})}\n\n"
                        break
                    else:
                        yield f"data: {json.dumps({'type': 'log', 'message': msg})}\n\n"
                except queue.Empty:
                    yield f"data: {json.dumps({'type': 'keepalive'})}\n\n"

        return Response(generate(), mimetype='text/event-stream')

# Download File Endpoint
@ns_files.route('/download/<filename>')
class DownloadFile(Resource):
    @login_required
    def get(self, filename):
        """Download processed result file"""
        try:
            username = current_user.email.split('@')[0]
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], username, filename)

            if not os.path.exists(filepath):
                return {'error': i18n.t('err_file_not_found')}, 404

            return send_file(filepath, as_attachment=True)
        except Exception as e:
            return {'error': str(e)}, 500

# List Files Endpoint
@ns_files.route('/files')
class ListFiles(Resource):
    @login_required
    def get(self):
        """List all files for current user"""
        username = current_user.email.split('@')[0]
        user_folder = os.path.join(app.config['UPLOAD_FOLDER'], username)

        if not os.path.exists(user_folder):
            return {'success': True, 'files': []}, 200

        files = []
        for filename in os.listdir(user_folder):
            file_path = os.path.join(user_folder, filename)
            if os.path.isfile(file_path):
                stats = os.stat(file_path)
                files.append({
                    'name': filename,
                    'size': stats.st_size,
                    'created_at': datetime.fromtimestamp(stats.st_mtime).isoformat(),
                    'url': f'/api/download/{filename}'
                })

        files.sort(key=lambda x: x['created_at'], reverse=True)
        return {'success': True, 'files': files}, 200

# Delete File Endpoint
@ns_files.route('/files/<filename>')
class DeleteFile(Resource):
    @login_required
    def delete(self, filename):
        """Delete a specific file"""
        username = current_user.email.split('@')[0]
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], username, filename)

        if not os.path.exists(filepath):
            return {'success': False, 'error': {'code': 'ERR_FILE_NOT_FOUND', 'message': i18n.t('err_file_not_found')}}, 404

        try:
            os.remove(filepath)
            return {'success': True, 'message': f'File {filename} deleted'}, 200
        except Exception as e:
            return {'success': False, 'error': {'code': 'ERR_DELETE', 'message': str(e)}}, 500

# Get History Endpoint
@ns_processing.route('/history')
class GetHistory(Resource):
    @login_required
    def get(self):
        """Get processing history for current user"""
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

        return {'success': True, 'data': history}, 200


# Get Results Endpoint
@ns_processing.route('/results')
class GetResults(Resource):
    @login_required
    def get(self):
        """Return result files from the most recent completed job for the current user"""
        job = Job.query.filter_by(
            user_id=current_user.id, status='completed'
        ).order_by(Job.created_at.desc()).first()

        if not job or not job.result_files:
            return {'success': False, 'error': 'No results available'}, 404

        username = current_user.email.split('@')[0]
        user_folder = os.path.join(app.config['UPLOAD_FOLDER'], username)
        filenames = json.loads(job.result_files)

        files = []
        for filename in filenames:
            filepath = os.path.join(user_folder, filename)
            if os.path.exists(filepath):
                files.append({
                    'name': filename,
                    'type': _get_result_file_type(filename),
                    'url': f'/api/download/{filename}'
                })

        return {'success': True, 'files': files}, 200


# Template Library Endpoints
TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'minute_templates')

@ns_processing.route('/templates')
class ListTemplates(Resource):
    def get(self):
        """List available minute templates from the minute_templates directory"""
        import re
        templates = []
        if not os.path.exists(TEMPLATE_DIR):
            return {'success': True, 'templates': []}, 200

        for fname in sorted(os.listdir(TEMPLATE_DIR)):
            if not fname.endswith('.md') or fname == 'README.md':
                continue
            fpath = os.path.join(TEMPLATE_DIR, fname)
            try:
                with open(fpath, 'r', encoding='utf-8') as f:
                    content = f.read()
                match = re.search(r'^template:\s*(.+)$', content, re.MULTILINE)
                name = match.group(1).strip() if match else fname.replace('_', ' ').replace('.md', '').title()
                templates.append({'file': fname, 'name': name})
            except Exception:
                continue

        return {'success': True, 'templates': templates}, 200


@ns_processing.route('/templates/<path:filename>')
class GetTemplate(Resource):
    def get(self, filename):
        """Return the raw content of a single template file"""
        if '..' in filename or filename.startswith('/'):
            return {'success': False, 'error': 'Invalid filename'}, 400
        fpath = os.path.join(TEMPLATE_DIR, filename)
        if not os.path.exists(fpath):
            return {'success': False, 'error': 'Template not found'}, 404
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                content = f.read()
            # Strip YAML frontmatter before sending to the browser
            content = re.sub(r'^---\n.*?\n---\n', '', content, flags=re.DOTALL)
            return {'success': True, 'content': content}, 200
        except Exception as e:
            return {'success': False, 'error': str(e)}, 500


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
            if not user.is_confirmed:
                flash(i18n.t('flash_please_confirm'), 'warning')
                return render_template('login.html')
            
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
        email = request.form.get('email').lower().strip()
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
        new_user.is_confirmed = False # Explicitly not confirmed
        db.session.add(new_user)
        db.session.commit()
        
        # Send Confirmation Email
        token = serializer.dumps(email, salt='email-confirm-salt')
        link = url_for('confirm_account', token=token, _external=True)
        
        html_content = f"""
        <h3>Welcome to Audio To Minutes</h3>
        <p>Please click the link below to confirm your account and start using the application:</p>
        <p><a href="{link}">{link}</a></p>
        <p>If you did not create this account, please ignore this email.</p>
        """
        send_email(email, "Confirm Your Account - Audio To Minutes", html_content)

        flash(i18n.t('flash_register_success'), 'info')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/confirm-account/<token>')
def confirm_account(token):
    try:
        email = serializer.loads(token, salt='email-confirm-salt', max_age=86400) # 24 hours
    except Exception:
        flash(i18n.t('flash_confirmation_invalid'), 'error')
        return redirect(url_for('login'))

    user = User.query.filter_by(email=email).first()
    if user:
        if user.is_confirmed:
            flash(i18n.t('flash_account_confirmed'), 'info')
        else:
            user.is_confirmed = True
            db.session.commit()
            flash(i18n.t('flash_account_confirmed'), 'success')
        return redirect(url_for('login'))
    else:
        flash(i18n.t('flash_user_not_found'), 'error')
        return redirect(url_for('login'))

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

# =============================================== CLI COMMANDS ===============================================

# %%

import click

@app.cli.command('reset-password')
@click.argument('email')
@click.password_option(prompt='New password', confirmation_prompt='Confirm password')
def reset_password_cli(email, password):
    """Reset a user's password directly in the DB (no email required).

    Usage:\n
        flask reset-password user@infinite.com
    """
    user = User.query.filter_by(email=email.lower().strip()).first()
    if not user:
        click.echo(f"Error: No user found with email '{email}'", err=True)
        raise SystemExit(1)
    user.set_password(password)
    db.session.commit()
    click.echo(f"Password successfully reset for {email}")


@app.cli.command('test-email')
@click.argument('to')
def test_email_cli(to):
    """Send a test email to verify SMTP configuration.

    Usage:\n
        flask test-email recipient@example.com
    """
    server   = app.config.get('MAIL_SERVER', 'NOT SET')
    port     = app.config.get('MAIL_PORT', 'NOT SET')
    username = app.config.get('MAIL_USERNAME', 'NOT SET')
    sender   = app.config.get('MAIL_DEFAULT_SENDER', 'NOT SET')

    click.echo(f"SMTP Server : {server}:{port}")
    click.echo(f"From        : {sender} (login: {username})")
    click.echo(f"To          : {to}")
    click.echo("Sending...")

    try:
        from flask_mail import Message as MailMessage
        msg = MailMessage(
            subject="[ATM] Test email — SMTP OK",
            recipients=[to],
            html=(
                "<h2>Audio-to-Minutes — SMTP Test</h2>"
                "<p>If you receive this, the mail configuration is working correctly.</p>"
                f"<p><small>Server: {server}:{port} | Sender: {sender}</small></p>"
            ),
            sender=sender
        )
        mail.send(msg)
        click.echo("Email sent successfully.")
    except Exception as e:
        click.echo(f"ERROR sending email: {e}", err=True)
        raise SystemExit(1)


@app.cli.command('test-email-graph')
@click.argument('to')
def test_email_graph_cli(to):
    """Send a test email via Microsoft Graph API to verify OAuth2 configuration.

    Usage:\n
        flask test-email-graph recipient@example.com
    """
    tenant_id = os.getenv('AZURE_TENANT_ID', 'NOT SET')
    client_id = os.getenv('AZURE_CLIENT_ID', 'NOT SET')
    sender    = os.getenv('MAIL_SENDER_ADDRESS', 'NOT SET')
    secret_ok = 'SET' if os.getenv('AZURE_CLIENT_SECRET') else 'NOT SET'

    click.echo(f"Tenant ID   : {tenant_id}")
    click.echo(f"Client ID   : {client_id}")
    click.echo(f"Sender      : {sender}")
    click.echo(f"Secret      : {secret_ok}")
    click.echo(f"To          : {to}")
    click.echo("Sending via Graph API...")

    try:
        from email_graph import send_email_graph
        send_email_graph(
            to=to,
            subject="[ATM] Test email — Graph API OK",
            html_body=(
                "<h2>Audio-to-Minutes — Graph API Test</h2>"
                "<p>Si recibes este correo, la configuración de Microsoft Graph API funciona correctamente.</p>"
                f"<p><small>Tenant: {tenant_id} | Sender: {sender}</small></p>"
            ),
        )
        click.echo("Email sent successfully.")
    except Exception as e:
        click.echo(f"ERROR sending email: {e}", err=True)
        raise SystemExit(1)


@app.cli.command('confirm-user')
@click.argument('email')
def confirm_user_cli(email):
    """Mark a user account as confirmed (bypasses email confirmation).

    Usage:\n
        flask confirm-user user@infinite.com
    """
    user = User.query.filter_by(email=email.lower().strip()).first()
    if not user:
        click.echo(f"Error: No user found with email '{email}'", err=True)
        raise SystemExit(1)
    if user.is_confirmed:
        click.echo(f"Account for {email} is already confirmed.")
        return
    user.is_confirmed = True
    db.session.commit()
    click.echo(f"Account confirmed for {email}. User can now log in.")

@app.cli.command('cleanup')
@click.option('--max-age', default=0, help='Delete files older than N hours. Default: 0 (delete all).')
def cleanup_cli(max_age):
    """Manually trigger upload folder cleanup.

    Usage:\n
        flask cleanup              # delete all files\n
        flask cleanup --max-age 6  # delete files older than 6 hours
    """
    folder = app.config['UPLOAD_FOLDER']
    click.echo(f"Upload folder : {folder}")
    click.echo(f"Max age (hrs) : {max_age if max_age > 0 else 'all files'}")
    click.echo("Running cleanup...")
    cleanup_uploads(folder, max_age_hours=max_age)
    click.echo("Done.")

    
@app.cli.command('cleanup')
@click.option('--max-age', default=0, help='Delete files older than N hours. Default: 0 (delete all).')
def cleanup_cli(max_age):
    """Manually trigger upload folder cleanup.

    Usage:\n
        flask cleanup              # delete all files\n
        flask cleanup --max-age 6  # delete files older than 6 hours
    """
    folder = app.config['UPLOAD_FOLDER']
    click.echo(f"Upload folder : {folder}")
    click.echo(f"Max age (hrs) : {max_age if max_age > 0 else 'all files'}")
    click.echo("Running cleanup...")
    cleanup_uploads(folder, max_age_hours=max_age)
    click.echo("Done.")


# Register the API Blueprint (must be after all endpoints are defined)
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
