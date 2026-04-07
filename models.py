# Compatibility shim — re-exports from models/ package.
# app.py and any other consumer can keep using: from models import db, User, Job
from models.database import db
from models.user import User
from models.job import Job

__all__ = ['db', 'User', 'Job']
