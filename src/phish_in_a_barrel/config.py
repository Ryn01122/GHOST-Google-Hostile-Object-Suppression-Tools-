import os
import sys

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, relative_path)

# Path to the Service Account JSON key file
# Ensure this file is secure and not committed to version control if using git
SERVICE_ACCOUNT_FILE = resource_path('service_account.json')

# The email of a Super Admin user to impersonate
# This is required for Domain-Wide Delegation to work
ADMIN_USER_EMAIL = 'admin@example.com'

# Scopes required for the script
SCOPES = [
    'https://www.googleapis.com/auth/admin.directory.user.readonly',
    'https://www.googleapis.com/auth/admin.directory.user.security',
    'https://www.googleapis.com/auth/admin.reports.audit.readonly',
    'https://mail.google.com/'
]
