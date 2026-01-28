import os
from google.oauth2 import service_account
from googleapiclient.discovery import build
try:
    from . import config
except ImportError:
    import config


def get_service(api_name, version, scopes, subject=None):
    """
    Authenticates and returns a Google API service object using a Service Account.
    
    Args:
        api_name (str): The name of the API (e.g., 'gmail', 'admin').
        version (str): The version of the API (e.g., 'v1', 'directory_v1').
        scopes (list): List of scopes required.
        subject (str, optional): The email of the user to impersonate. 
                                 If None, uses the ADMIN_USER_EMAIL from config.
        
    Returns:
        Resource: The authenticated Google API service resource.
    """
    if not os.path.exists(config.SERVICE_ACCOUNT_FILE):
        raise FileNotFoundError(f"Service account file not found at: {config.SERVICE_ACCOUNT_FILE}")

    creds = service_account.Credentials.from_service_account_file(
        config.SERVICE_ACCOUNT_FILE, scopes=scopes
    )

    # Impersonate the specified user or the admin
    impersonate_target = subject if subject else config.ADMIN_USER_EMAIL
    delegated_creds = creds.with_subject(impersonate_target)

    service = build(api_name, version, credentials=delegated_creds)
    return service

def get_gmail_service(user_email):
    """Returns an authenticated Gmail API service for a specific user."""
    return get_service('gmail', 'v1', config.SCOPES, subject=user_email)

def get_admin_service():
    """Returns an authenticated Admin SDK Directory API service."""
    return get_service('admin', 'directory_v1', config.SCOPES)

def get_reports_service():
    """Returns an authenticated Admin SDK Reports API service."""
    return get_service('admin', 'reports_v1', config.SCOPES)
