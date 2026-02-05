GHOST (Google Hostile Object Suppression Tools)
GHOST is a collection of Python-based tools designed to assist Google Workspace administrators with high-stakes operations, including calendar management, document blocking, phishing remediation, and Chromebook asset management.

By condensing powerful Admin SDK functions into a single interface, GHOST allows for rapid response to domain-wide issues.

Included Tools
Calendar Nuke: Bulk remove calendar events based on keywords, time ranges, and specific target groups.

DocBlocker: Block access to specific Google Docs or Drive files by URL for targeted Organizational Units (OUs) using Chrome Policy.

Phish in a Barrel: Rapidly search for and remediate phishing emails across all user mailboxes.

Asset Manager: Query Chromebook hardware information and perform bulk updates to asset tags.

Prerequisites
Python 3.10+ (only if running from source)

Google Cloud Project with the following APIs enabled:

Admin SDK (Directory API, Reports API)

Google Calendar API

Gmail API

Google Drive API

Chrome Policy API

Service Account with Domain-Wide Delegation.

Setup Instructions
1. Google Cloud Configuration
Create a project in the Google Cloud Console.

Enable the required APIs listed in the Prerequisites section.

Create a Service Account, download the JSON key file, and keep it secure.

Enable Domain-Wide Delegation for the Service Account.

Grant the Service Account the following OAuth Scopes in the Google Admin Console (Security > Access and data control > API controls > Manage Domain Wide Delegation):

https://www.googleapis.com/auth/admin.directory.user.readonly

https://www.googleapis.com/auth/admin.directory.user

https://www.googleapis.com/auth/admin.directory.device.chromeos

https://www.googleapis.com/auth/admin.reports.audit.readonly

https://www.googleapis.com/auth/calendar

https://mail.google.com/

https://www.googleapis.com/auth/drive

https://www.googleapis.com/auth/chrome.management.policy

2. Local Configuration
The Files: Ensure the GHOST.exe (or source scripts), service_account.json, and config.json are all located in the same folder.

Service Account: Use service_account_template.txt as a reference for the required structure. Rename your downloaded JSON key to service_account.json.

Config: Rename config_template.txt to config.json and update the following:

Global.admin_email: The email of a Super Admin user to impersonate.

CalendarNuke.target_groups: Define your domain's specific groups (e.g., Staff, Students).

DocBlocker.customer_id: Your Google Workspace Customer ID.

DocBlocker.ou_mappings: Map the unique OU IDs for your organization.

Troubleshooting
403 Forbidden / "Inadequate Requirements": Usually indicates Domain-Wide Delegation (DWD) is still propagating. This can take up to 24 hours. Ensure the Client ID in the Admin Console matches the Service Account's Unique ID.

DocBlocker Limit: The Chrome Policy API currently has a limit of 1,000 URLs per policy.

Antivirus Flags: Because the executable is a compiled Python script, Windows Defender or other EDRs may flag it as a "Heuristic" threat. This is a false positive; users are encouraged to audit the source code in the /src folder.

Disclaimer
USE AT YOUR OWN RISK.

GHOST (Google Hostile Object Suppression Tools) is provided "as is" without warranty of any kind. These tools perform powerful administrative actions across a Google Workspace domain.

By using these tools, you acknowledge and agree that:

Irreversible Actions: Many actions (specifically Calendar Nuke and Phish in a Barrel) are permanent and cannot be undone via the tool.

Testing: You should always test these tools on a test OU or a single user account before deploying domain-wide.

Responsibility: The author is not responsible for any data loss, service disruptions, or unintended consequences resulting from the use or misuse of this software.

Compliance: You are responsible for ensuring your use of these tools complies with your organization's policies and local laws.