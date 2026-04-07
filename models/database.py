# Compatibility shim — real implementation moved to src/models/database.py
from src.models.database import db

__all__ = ['db']
