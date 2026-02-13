from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """
    User model for storing credentials and configuration.
    
    Attributes:
        id (int): Primary key.
        email (str): Unique email address (@infinite.com).
        password_hash (str): Hashed password.
        hf_token (str): User's Hugging Face token.
        ollama_token (str): User's Ollama token.
    """
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    hf_token = db.Column(db.String(255), nullable=True)
    ollama_token = db.Column(db.String(255), nullable=True)
    is_confirmed = db.Column(db.Boolean, default=False)

    def set_password(self, password):
        """Encrypt and store the password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify the password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email}>'


class Job(db.Model):
    """
    Job model for tracking processing history.

    Attributes:
        id (int): Primary key.
        user_id (int): Foreign key to User.
        original_filename (str): Original uploaded filename.
        status (str): Job status: "processing", "completed", "failed".
        whisper_model (str): Whisper model used for transcription.
        created_at (datetime): When the job was created.
        completed_at (datetime): When the job finished (nullable).
        result_files (str): JSON string with output filenames.
        error_message (str): Error message if job failed (nullable).
    """
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    original_filename = db.Column(db.String(500))
    status = db.Column(db.String(20))
    whisper_model = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    result_files = db.Column(db.Text, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    user = db.relationship('User', backref='jobs')

    def __repr__(self):
        return f'<Job {self.id} - {self.status}>'
