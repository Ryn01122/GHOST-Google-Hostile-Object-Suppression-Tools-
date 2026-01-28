import os
import json
import sys
from google.oauth2 import service_account
from googleapiclient.discovery import build

SCOPES = [
    'https://www.googleapis.com/auth/admin.directory.orgunit',
    'https://www.googleapis.com/auth/chrome.management.policy',
    'https://www.googleapis.com/auth/drive'
]

def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

# Fallback default
DEFAULT_SERVICE_ACCOUNT_FILE = 'service_account.json'

class Auth:
    def __init__(self, service_account_path=None):
        self.creds = None
        self.services = {}
        
        if service_account_path:
            self.service_account_path = service_account_path
        else:
             # Try to find it in current or base path
             path = os.path.join(get_base_path(), DEFAULT_SERVICE_ACCOUNT_FILE)
             if not os.path.exists(path):
                 # Try current working directory
                 if os.path.exists(DEFAULT_SERVICE_ACCOUNT_FILE):
                     path = DEFAULT_SERVICE_ACCOUNT_FILE
                 # Try parent directory (for dev mode in launcher)
                 elif os.path.exists(os.path.join(os.path.dirname(get_base_path()), DEFAULT_SERVICE_ACCOUNT_FILE)):
                     path = os.path.join(os.path.dirname(get_base_path()), DEFAULT_SERVICE_ACCOUNT_FILE)
             self.service_account_path = path

        self.authenticate()

    def authenticate(self):
        if not os.path.exists(self.service_account_path):
            raise FileNotFoundError(f"Service account file not found: {self.service_account_path}")
        
        self.creds = service_account.Credentials.from_service_account_file(
            self.service_account_path, scopes=SCOPES
        )
        
        pass

    def get_service(self, service_name, version, subject=None):
        if subject:
            delegated_creds = self.creds.with_subject(subject)
            return build(service_name, version, credentials=delegated_creds)
        return build(service_name, version, credentials=self.creds)
