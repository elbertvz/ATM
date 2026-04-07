# Compatibility shim — real implementation moved to src/services/email_graph.py
from src.services.email_graph import send_email_graph, _get_msal_app, _get_access_token

__all__ = ['send_email_graph']
