# Compatibility shim — real implementation moved to src/models/
from src.models.database import db
from src.models.user import User
from src.models.job import Job

__all__ = ['db', 'User', 'Job']
