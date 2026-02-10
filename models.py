from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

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

    def set_password(self, password):
        """Encrypt and store the password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify the password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email}>'
