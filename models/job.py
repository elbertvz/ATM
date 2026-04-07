from datetime import datetime
from .database import db


class Job(db.Model):
    """
    Job model for tracking processing history.

    Attributes
    ----------
    id : int
        Primary key.
    user_id : int
        Foreign key to User.
    original_filename : str
        Original uploaded filename.
    status : str
        Job status: "processing", "completed", "failed".
    whisper_model : str
        Whisper model used for transcription.
    created_at : datetime
        When the job was created.
    completed_at : datetime
        When the job finished (nullable).
    result_files : str
        JSON string with output filenames.
    error_message : str
        Error message if job failed (nullable).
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
