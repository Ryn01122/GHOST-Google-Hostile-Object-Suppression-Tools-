from googleapiclient.errors import HttpError
try:
    from . import auth
except ImportError:
    import auth


def get_all_users(admin_service, domain=None):
    """
    Retrieves a list of all users in the domain.
    Args:
        admin_service: Authenticated Admin SDK service.
        domain (str): Optional domain to filter by (e.g., 'example.com').
    """
    users = []
    page_token = None
    while True:
        try:
            kwargs = {
                'maxResults': 500,
                'pageToken': page_token,
                'query': 'isSuspended=false',
                'fields': 'users(primaryEmail),nextPageToken'
            }
            
            if domain:
                kwargs['domain'] = domain
            else:
                kwargs['customer'] = 'my_customer'
                
            results = admin_service.users().list(**kwargs).execute()
            users.extend([user['primaryEmail'] for user in results.get('users', [])])
            page_token = results.get('nextPageToken')
            if not page_token:
                break
        except HttpError as error:
            print(f"An error occurred getting users: {error}")
            break
    return users

def search_messages(user_email, query):
    """
    Searches for messages matching the query for a specific user.
    Returns a list of dictionaries: {'id': msg_id, 'subject': subject_line}
    """
    messages = []
    try:
        service = auth.get_gmail_service(user_email)
        
        # Initial search to get IDs
        response = service.users().messages().list(userId='me', q=query).execute()
        
        found_msgs = []
        if 'messages' in response:
            found_msgs.extend(response['messages'])
        
        while 'nextPageToken' in response:
            page_token = response['nextPageToken']
            response = service.users().messages().list(userId='me', q=query, pageToken=page_token).execute()
            if 'messages' in response:
                found_msgs.extend(response['messages'])
        
        # Fetch details (Subject) for found messages
        # Limit to first 10 to avoid excessive API calls if thousands found
        for msg in found_msgs[:10]: 
            try:
                detail = service.users().messages().get(userId='me', id=msg['id'], format='metadata', metadataHeaders=['Subject']).execute()
                subject = "No Subject"
                for header in detail.get('payload', {}).get('headers', []):
                    if header['name'] == 'Subject':
                        subject = header['value']
                        break
                messages.append({'id': msg['id'], 'subject': subject})
            except HttpError:
                # If we can't get details, just add the ID
                messages.append({'id': msg['id'], 'subject': "Error fetching subject"})
        
        # For the rest, just add IDs (optimization)
        for msg in found_msgs[10:]:
             messages.append({'id': msg['id'], 'subject': "(Subject not fetched for bulk results)"})
                
    except HttpError as error:
        print(f"An error occurred searching messages for {user_email}: {error}")
    
    return messages

def get_recipients_from_logs(reports_service, sender=None, subject=None, days_back=7):
    """
    Searches Gmail logs for recipients of emails matching criteria.
    
    Args:
        reports_service: Authenticated Reports API service.
        sender (str): Sender email address.
        subject (str): Email subject.
        days_back (int): How many days back to search.
        
    Returns:
        set: A set of recipient email addresses.
    """
    import datetime
    
    recipients = set()
    
    # Calculate start and end time (RFC 3339 format)
    now = datetime.datetime.utcnow()
    start_time = (now - datetime.timedelta(days=days_back)).isoformat("T") + "Z"
    end_time = now.isoformat("T") + "Z"
    
    # Build filters
    filters = []
    # Note: Neither 'sender' nor 'subject' are filterable in the Reports API directly for Gmail delivery events.
    # We must filter everything client-side.
        
    filter_str = ",".join(filters)
    
    print(f"Searching logs (Client-side filtering for Sender/Subject)...")
    
    page_token = None
    while True:
        try:
            results = reports_service.activities().list(
                userKey='all',
                applicationName='gmail',
                eventName='delivery', # We only care about delivered emails
                filters=filter_str if filter_str else None,
                startTime=start_time,
                endTime=end_time,
                maxResults=1000,
                pageToken=page_token
            ).execute()
            
            items = results.get('items', [])
            for item in items:
                for event in item.get('events', []):
                    if event.get('name') == 'delivery':
                        # Check parameters for match AND extract recipient
                        event_subject = None
                        event_recipient = None
                        event_sender = None
                        
                        for param in event.get('parameters', []):
                            if param.get('name') == 'subject':
                                event_subject = param.get('value')
                            elif param.get('name') == 'recipient':
                                event_recipient = param.get('value')
                            elif param.get('name') == 'sender':
                                event_sender = param.get('value')
                        
                        # Client-side filtering
                        if subject and event_subject != subject:
                            continue
                        if sender and event_sender != sender:
                            continue
                            
                        if event_recipient:
                            recipients.add(event_recipient)
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
                
        except HttpError as error:
            print(f"An error occurred searching logs: {error}")
            break
            
    return recipients
