import os
import datetime
import sys
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Scopes required for the Admin SDK
SCOPES = ['https://www.googleapis.com/auth/admin.directory.device.chromeos']

# Service Account File Name - User needs to ensure this matches
# Default fallback
SERVICE_ACCOUNT_FILE = 'service_account.json'

# Admin Email to Impersonate (Required for accessing domain data via 'my_customer')
# The user needs to edit this file or simple input it here
ADMIN_USER_EMAIL = 'admin@example.com' 

def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_service_account_path():
    # If absolute, return
    if os.path.isabs(SERVICE_ACCOUNT_FILE):
        return SERVICE_ACCOUNT_FILE
    
    # Try finding it
    path = os.path.join(get_base_path(), SERVICE_ACCOUNT_FILE)
    if os.path.exists(path):
        return path
    
    # Try CWD
    if os.path.exists(SERVICE_ACCOUNT_FILE):
        return SERVICE_ACCOUNT_FILE
        
    # Try parent (dev)
    parent_path = os.path.join(os.path.dirname(get_base_path()), SERVICE_ACCOUNT_FILE)
    if os.path.exists(parent_path):
        return parent_path
        
    return SERVICE_ACCOUNT_FILE # Return original to let it fail or use CWD default logic

def get_service():
    """Authenticates and returns the Google Admin SDK service."""
    sa_path = get_service_account_path()
    
    if not os.path.exists(sa_path):
        raise FileNotFoundError(f"Could not find {sa_path}. Please copy your service account JSON file to the GHOST folder.")

    creds = service_account.Credentials.from_service_account_file(
        sa_path, scopes=SCOPES)
    
    # Impersonate the admin user to access the domain's data
    # 'my_customer' alias only works when acting as a user in that customer.
    if ADMIN_USER_EMAIL != 'admin@example.com':
        creds = creds.with_subject(ADMIN_USER_EMAIL)
    
    service = build('admin', 'directory_v1', credentials=creds)
    return service

def lookup_device(serial_number):
    """
    Searches for a Chromebook by Serial Number.
    Returns the device resource object or None if not found.
    """
    service = get_service()
    
    # The list method supports query string. 'id' corresponds to the serial number or unique device ID.
    # Reverting to 'id:' as it is the standard for searching by Serial Number in this API.
    results = service.chromeosdevices().list(customerId='my_customer', query=f'id:{serial_number}').execute()
    devices = results.get('chromeosdevices', [])
    
    if not devices:
        return None
    
    # Return the first match (Serial numbers should be unique)
    return devices[0]

def update_device_asset_tag(resource_id, new_asset_tag):
    """
    Updates the annotatedAssetId for a specific device.
    """
    service = get_service()
    
    body = {
        'annotatedAssetId': new_asset_tag
    }
    
    updated_device = service.chromeosdevices().patch(
        customerId='my_customer',
        resourceId=resource_id,
        body=body
    ).execute()
    
    return updated_device

def lookup_device(serial_number):
    """
    Searches for a Chromebook by Serial Number.
    Returns the device resource object or None if not found.
    """
    service = get_service()
    
    # The list method supports query string. 'id' corresponds to the serial number or unique device ID.
    # Reverting to 'id:' as it is the standard for searching by Serial Number in this API.
    results = service.chromeosdevices().list(customerId='my_customer', query=f'id:{serial_number}').execute()
    devices = results.get('chromeosdevices', [])
    
    if not devices:
        return None
    
    # Return the first match (Serial numbers should be unique)
    return devices[0]

def update_device_asset_tag(resource_id, new_asset_tag):
    """
    Updates the annotatedAssetId for a specific device.
    """
    service = get_service()
    
    body = {
        'annotatedAssetId': new_asset_tag
    }
    
    updated_device = service.chromeosdevices().patch(
        customerId='my_customer',
        resourceId=resource_id,
        body=body
    ).execute()
    
    return updated_device
