# ==========================================================================================
# File Name    : src/services/email_graph.py
# Project      : Audio-to-Minutes
# Module       : Microsoft Graph API Email Service (canonical location)
# ==========================================================================================

"""
Microsoft Graph API email sender.

Replaces Flask-Mail SMTP for tenants where Basic Auth is disabled.
Uses OAuth2 client credentials flow (app-only, no user login required).
"""

import os
import logging
import requests
from msal import ConfidentialClientApplication

logger = logging.getLogger(__name__)

_msal_app: ConfidentialClientApplication | None = None


def _get_msal_app() -> ConfidentialClientApplication:
    """Lazy singleton for the MSAL confidential client."""
    global _msal_app
    if _msal_app is None:
        tenant_id = os.environ["AZURE_TENANT_ID"]
        client_id = os.environ["AZURE_CLIENT_ID"]
        client_secret = os.environ["AZURE_CLIENT_SECRET"]
        _msal_app = ConfidentialClientApplication(
            client_id,
            authority=f"https://login.microsoftonline.com/{tenant_id}",
            client_credential=client_secret,
        )
    return _msal_app


def _get_access_token() -> str:
    """Acquire an access token using the client credentials flow."""
    result = _get_msal_app().acquire_token_for_client(
        scopes=["https://graph.microsoft.com/.default"]
    )
    if "access_token" not in result:
        error = result.get("error_description", result.get("error", "Unknown error"))
        raise RuntimeError(f"MSAL token acquisition failed: {error}")
    return result["access_token"]


def send_email_graph(
    to: str | list[str],
    subject: str,
    html_body: str,
    cc: list[str] | None = None,
    attachments: list[tuple[str, str]] | None = None,
) -> None:
    """Send an email via Microsoft Graph API.

    Parameters
    ----------
    to:
        Primary recipient(s). String or list of email addresses.
    subject:
        Email subject line.
    html_body:
        HTML content for the email body.
    cc:
        Optional list of CC email addresses.
    attachments:
        Optional list of (display_filename, file_path) tuples.
        Files are read and base64-encoded automatically.
    """
    import base64

    sender = os.environ["MAIL_SENDER_ADDRESS"]
    token = _get_access_token()

    to_list = [to] if isinstance(to, str) else to
    recipients = [{"emailAddress": {"address": addr}} for addr in to_list]
    cc_recipients = [{"emailAddress": {"address": addr}} for addr in (cc or []) if addr and addr not in to_list]

    message: dict = {
        "subject": subject,
        "body": {"contentType": "HTML", "content": html_body},
        "toRecipients": recipients,
    }
    if cc_recipients:
        message["ccRecipients"] = cc_recipients

    if attachments:
        graph_attachments = []
        for display_name, file_path in attachments:
            try:
                with open(file_path, "rb") as f:
                    encoded = base64.b64encode(f.read()).decode("utf-8")
                graph_attachments.append({
                    "@odata.type": "#microsoft.graph.fileAttachment",
                    "name": display_name,
                    "contentBytes": encoded,
                })
            except Exception as e:
                logger.warning(f"Could not attach {display_name}: {e}")
        if graph_attachments:
            message["attachments"] = graph_attachments

    endpoint = f"https://graph.microsoft.com/v1.0/users/{sender}/sendMail"
    response = requests.post(
        endpoint,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={"message": message, "saveToSentItems": True},
        timeout=30,
    )

    if response.status_code != 202:
        raise RuntimeError(
            f"Graph API error {response.status_code}: {response.text}"
        )

    logger.info(f"Email sent via Graph API to {to_list}")
