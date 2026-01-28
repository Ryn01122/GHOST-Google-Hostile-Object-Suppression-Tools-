from googleapiclient.errors import HttpError
try:
    from . import auth
except ImportError:
    import auth


def trash_messages(user_email, message_ids):
    """
    Moves messages to trash for a specific user.
    """
    if not message_ids:
        return 0
        
    try:
        service = auth.get_gmail_service(user_email)
        
        # Batch delete/trash
        batch = service.new_batch_http_request()
        
        # Gmail API batchModify is more efficient than individual requests
        body = {
            'ids': message_ids,
            'addLabelIds': ['TRASH']
        }
        service.users().messages().batchModify(userId='me', body=body).execute()
        return len(message_ids)
        
    except HttpError as error:
        print(f"An error occurred trashing messages for {user_email}: {error}")
        return 0

def delete_messages(user_email, message_ids):
    """
    Permanently deletes messages for a specific user.
    """
    if not message_ids:
        return 0
        
    try:
        service = auth.get_gmail_service(user_email)
        
        body = {
            'ids': message_ids
        }
        service.users().messages().batchDelete(userId='me', body=body).execute()
        return len(message_ids)
        
    except HttpError as error:
        print(f"An error occurred deleting messages for {user_email}: {error}")
        return 0

def reset_signin_cookies(user_email):
    """
    Resets the sign-in cookies for a user, forcing them to log in again.
    """
    try:
        print(f"[DEBUG] Attempting to sign out user: {user_email}")
        service = auth.get_admin_service()
        
        # Verify user exists and get primary email (handles aliases)
        try:
            user = service.users().get(userKey=user_email).execute()
            primary_email = user.get('primaryEmail')
            print(f"[DEBUG] Resolved '{user_email}' to Primary Email: '{primary_email}'")
        except HttpError as e:
            if e.resp.status == 404:
                print(f"[!] User '{user_email}' not found in directory. Cannot reset cookies.")
                return False
            raise e
            
        # The signOut method returns an empty body on success
        service.users().signOut(userKey=primary_email).execute()
        print(f"[SECURITY] Successfully reset sign-in cookies for {primary_email}")
        return True
    except HttpError as error:
        print(f"[!] Failed to reset cookies for {user_email}: {error}")
        return False
