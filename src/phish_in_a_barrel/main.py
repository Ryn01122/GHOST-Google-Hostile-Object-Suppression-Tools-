import argparse
try:
    from . import auth
    from . import search
    from . import remediate
except ImportError:
    import auth
    import search
    import remediate
import sys
import time

import concurrent.futures

def process_user(user_email, query, action, dry_run):
    """
    Scans a single user's mailbox and performs remediation.
    Returns a tuple: (user_email, found_count, remediated_count, error_message)
    """
    found = 0
    remediated = 0
    error = None
    message_ids = []
    subjects = []
    starttime = time.time()
    
    try:
        messages = search.search_messages(user_email, query)
        if messages:
            found = len(messages)
            # message_ids = [msg['id'] for msg in messages]
            # subjects = [msg['subject'] for msg in messages if msg.get('subject') and msg['subject'] != "(Subject not fetched for bulk results)"]
            
            if not dry_run:
                message_ids = [msg['id'] for msg in messages]
                if action == 'trash':
                    remediated = remediate.trash_messages(user_email, message_ids)
                elif action == 'delete':
                    remediated = remediate.delete_messages(user_email, message_ids)
    except Exception as e:
        error = str(e)
        
    print(f"{int(.5+time.time()-starttime)} Finished user {user_email}")
    return user_email, found, remediated, error, messages

def main():
    parser = argparse.ArgumentParser(description='Automate phishing email removal.')
    
    # Search Criteria
    parser.add_argument('--query', help='Gmail search query (e.g., "from:bad@actor.com"). Use this OR --sender/--subject.')
    parser.add_argument('--sender', help='Sender email address (for Log Search)')
    parser.add_argument('--subject', help='Email subject (for Log Search)')
    parser.add_argument('--message-id', help='Message-ID header value (e.g., <12345@example.com>)')
    
    # Action
    parser.add_argument('--action', choices=['trash', 'delete'], default='delete', help='Action to take on found emails (default: delete)')
    parser.add_argument('--dry-run', action='store_true', help='Scan without taking action')
    parser.add_argument('--workers', type=int, default=50, help='Number of concurrent threads (default: 50)')
    parser.add_argument('--days', type=int, default=7, help='Number of days to search back in logs (default: 7)')
    parser.add_argument('--domain', help='Domain to scan (e.g. example.com). If omitted, scans all domains.')
    parser.add_argument('--reset-sender', action='store_true', help='Reset sign-in cookies of the sender (Internal only)')
    parser.add_argument('--use-logs', action='store_true', help='Use Reports API to find recipients (Optional, default: False)')
    
    args = parser.parse_args()
    
    # Validation
    if args.reset_sender and not args.sender:
        print("Error: --reset-sender requires --sender to be specified.")
        sys.exit(1)
    
    if not args.query and not (args.sender or args.subject or args.message_id):
        print("Error: You must provide either --query OR (--sender, --subject, or --message-id)")
        sys.exit(1)
        
    # Construct Gmail Query if not provided
    if not args.query:
        parts = []
        if args.sender:
            parts.append(f"from:{args.sender}")
        if args.subject:
            parts.append(f"subject:({args.subject})")
        if args.message_id:
            parts.append(f"rfc822msgid:{args.message_id}")
        args.query = " ".join(parts)
        print(f"Constructed Gmail Query: {args.query}")
    
    # Append time filter to query to optimize Gmail search
    if args.days:
        args.query += f" newer_than:{args.days}d"
        print(f"Added time filter: newer_than:{args.days}d")
    
    print(f"Starting scan with query: '{args.query}'")
    if args.dry_run:
        print("DRY RUN MODE: No emails will be deleted.")
    else:
        print(f"ACTION: {args.action.upper()}")
        
    # Handle Sender Remediation (Security)
    if args.reset_sender and args.sender and not args.dry_run:
        print(f"Attempting to reset cookies for sender: {args.sender}")
        remediate.reset_signin_cookies(args.sender)
        
    try:
        users_to_scan = []
        
        # STRATEGY 1: Log Search (Only if explicitly requested)
        if args.use_logs and (args.sender or args.subject):
            print("Authenticating for Reports API...")
            reports_service = auth.get_reports_service()
            
            print("Searching logs for recipients...")
            recipients = search.get_recipients_from_logs(
                reports_service, 
                sender=args.sender, 
                subject=args.subject, 
                days_back=args.days
            )
            users_to_scan = list(recipients)
            print(f"Found {len(users_to_scan)} recipients in logs.")
            
        # STRATEGY 2: Scan All Active Users (Default)
        else:
            if args.use_logs:
                print("Warning: --use-logs specified but no sender/subject provided. Falling back to scan all.")
            
            print("Scanning ALL active users (Direct Gmail Search).")
            print("Authenticating as Admin...")
            admin_service = auth.get_admin_service()
            print("Fetching user list...")
            users_to_scan = search.get_all_users(admin_service, domain=args.domain)
            #users_to_scan = ["admin@example.com"]
            print(f"Found {len(users_to_scan)} active users.")
        
        if not users_to_scan:
            print("No users to scan. Exiting.")
            sys.exit(0)
            
        total_found = 0
        total_remediated = 0
        
        # Parallel Execution
        print(f"Scanning {len(users_to_scan)} users with {args.workers} threads...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
            # Submit all tasks
            future_to_user = {executor.submit(process_user, user, args.query, args.action, args.dry_run): user for user in users_to_scan}
            
            completed_count = 0
            total_users = len(users_to_scan)
            
            for future in concurrent.futures.as_completed(future_to_user):
                completed_count += 1
                user_email, found, remediated, error, messages = future.result()
                
                # Update progress bar-like status
                print(f"Progress: {completed_count}/{total_users} - Found: {total_found}", end='\r')
                
                if error:
                    # print(f"\n[!] Error scanning {user_email}: {error}")
                    pass # Suppress individual errors to keep output clean
                
                if found > 0:
                    print(f"\n[+] {user_email}: Found {found} messages", end='')
                    if not args.dry_run:
                        print(f", Remediated {remediated}", end='')
                    print("") # Newline
                    
                    total_found += found
                    total_remediated += remediated
            
    except Exception as e:
        print(f"\nCRITICAL ERROR: {e}")
        sys.exit(1)
        
    print("\n" + "="*30)
    print("SCAN COMPLETE")
    print(f"Total Messages Found: {total_found}")
    if not args.dry_run:
        print(f"Total Messages Remediated: {total_remediated}")
    print("="*30)

if __name__ == '__main__':
    main()
