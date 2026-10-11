"""
JARVIS Gmail Reader - Email Integration
Reads emails from Gmail using OAuth2 authentication.
"""

import os
import pickle
import base64
from datetime import datetime


class GmailReader:
    """Reads emails from Gmail using the Gmail API."""
    
    def __init__(self, credentials_file='memory/gmail_credentials.json', token_file='memory/gmail_token.pickle'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = None
        self.SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
        self.is_authenticated = False
        
        # Try to load existing token
        self._load_token()
    
    def _load_token(self):
        """Load saved token if it exists."""
        try:
            if os.path.exists(self.token_file):
                with open(self.token_file, 'rb') as token:
                    creds = pickle.load(token)
                    if creds and creds.valid:
                        self._build_service(creds)
                        return
                    elif creds and creds.expired and creds.refresh_token:
                        from google.auth.transport.requests import Request
                        creds.refresh(Request())
                        self._save_token(creds)
                        self._build_service(creds)
        except Exception as e:
            print(f"Gmail token load error: {e}")
    
    def _save_token(self, creds):
        """Save credentials token for future use."""
        try:
            os.makedirs(os.path.dirname(self.token_file), exist_ok=True)
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)
        except Exception as e:
            print(f"Gmail token save error: {e}")
    
    def _build_service(self, creds):
        """Build the Gmail API service."""
        try:
            from googleapiclient.discovery import build
            self.service = build('gmail', 'v1', credentials=creds)
            self.is_authenticated = True
        except Exception as e:
            print(f"Gmail service build error: {e}")
    
    def authenticate(self):
        """Authenticate with Gmail API using OAuth2."""
        if not os.path.exists(self.credentials_file):
            return ("To read emails, you need to set up Gmail API credentials. "
                    "Please get credentials from Google Cloud Console and save to "
                    f"{self.credentials_file}")
        
        try:
            from google_auth_oauthlib.flow import InstalledAppFlow
            
            flow = InstalledAppFlow.from_client_secrets_file(
                self.credentials_file, self.SCOPES
            )
            creds = flow.run_local_server(port=0)
            
            self._save_token(creds)
            self._build_service(creds)
            
            return "Gmail authentication successful! I can now read your emails."
        except Exception as e:
            return f"Gmail authentication failed: {e}"
    
    def get_unread_count(self):
        """Get the count of unread emails."""
        if not self.is_authenticated:
            return -1
        
        try:
            results = self.service.users().labels().get(
                userId='me', id='INBOX'
            ).execute()
            return results.get('messagesUnread', 0)
        except Exception as e:
            print(f"Gmail error: {e}")
            return -1
    
    def get_recent_emails(self, count=5, unread_only=False):
        """Get recent emails from inbox."""
        if not self.is_authenticated:
            return []
        
        try:
            query = 'is:unread' if unread_only else ''
            results = self.service.users().messages().list(
                userId='me', labelIds=['INBOX'], q=query, maxResults=count
            ).execute()
            
            messages = results.get('messages', [])
            emails = []
            
            for msg in messages[:count]:
                email_data = self.service.users().messages().get(
                    userId='me', id=msg['id'], format='metadata',
                    metadataHeaders=['From', 'Subject', 'Date']
                ).execute()
                
                headers = email_data.get('payload', {}).get('headers', [])
                email_info = {
                    'id': msg['id'],
                    'snippet': email_data.get('snippet', ''),
                    'from': '',
                    'subject': '',
                    'date': ''
                }
                
                for header in headers:
                    name = header['name'].lower()
                    if name == 'from':
                        # Extract just the name/email
                        from_val = header['value']
                        if '<' in from_val:
                            from_val = from_val.split('<')[0].strip().strip('"')
                        email_info['from'] = from_val
                    elif name == 'subject':
                        email_info['subject'] = header['value']
                    elif name == 'date':
                        email_info['date'] = header['value']
                
                emails.append(email_info)
            
            return emails
        except Exception as e:
            print(f"Gmail error: {e}")
            return []
    
    def read_emails_summary(self, count=3, unread_only=True):
        """Get a readable summary of recent emails."""
        if not self.is_authenticated:
            return "Gmail is not authenticated. Say 'authenticate gmail' to set up."
        
        emails = self.get_recent_emails(count, unread_only=unread_only)
        
        if not emails:
            return "No unread emails found." if unread_only else "No emails found."
        
        response = f"You have {len(emails)} {'unread ' if unread_only else ''}email{'s' if len(emails) > 1 else ''}. "
        
        for i, email in enumerate(emails, 1):
            sender = email['from'][:30] if email['from'] else 'Unknown'
            subject = email['subject'][:40] if email['subject'] else 'No subject'
            response += f"{i}. From {sender}: {subject}. "
        
        return response
    
    def check_credentials_exist(self):
        """Check if Gmail credentials file exists."""
        return os.path.exists(self.credentials_file)
    
    def get_setup_instructions(self):
        """Return instructions for setting up Gmail API."""
        return """To set up Gmail reading:

1. Go to https://console.cloud.google.com/
2. Create a new project (or select existing)
3. Enable the Gmail API
4. Go to Credentials > Create OAuth Client ID
5. Select "Desktop App"
6. Download the JSON credentials
7. Save it as: memory/gmail_credentials.json
8. Say "authenticate gmail" and sign in

After that, I can read your emails!"""


# Test if run directly
if __name__ == "__main__":
    gmail = GmailReader()
    print(f"Authenticated: {gmail.is_authenticated}")
    print(f"Credentials exist: {gmail.check_credentials_exist()}")
