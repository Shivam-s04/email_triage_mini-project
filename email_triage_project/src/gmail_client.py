import os.path
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Permissions
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

# Paths to credentials 
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREDS_PATH = os.path.join(BASE_DIR, 'credentials', 'credentials.json')
TOKEN_PATH = os.path.join(BASE_DIR, 'credentials', 'token.json')

def authenticate_gmail():
    """Handles OAuth2 login and returns the Gmail service."""
    creds = None
    
    # 1. Try to load existing token
    if os.path.exists(TOKEN_PATH):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        except Exception as e:
            print(f"⚠️ Invalid token, re-authenticating... {e}")
            creds = None

    # 2. If no valid token, let user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                # If refresh fails, force new login
                creds = None
        
        # Still no creds? Open the browser login
        if not creds:
            if not os.path.exists(CREDS_PATH):
                raise FileNotFoundError(f"⚠️ Missing credentials.json at {CREDS_PATH}")
            
            flow = InstalledAppFlow.from_client_secrets_file(CREDS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
            
        # Save the new token
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())

    return build('gmail', 'v1', credentials=creds)


def get_email_body(payload):
    """Recursively extracts text from email payload."""
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain':
                data = part['body'].get('data')
                if data:
                    return base64.urlsafe_b64decode(data).decode()
    elif 'body' in payload:
        data = payload['body'].get('data')
        if data:
            return base64.urlsafe_b64decode(data).decode()
    return "(No text content found)"

def fetch_recent_emails(max_results=5):
    """Fetches the last N emails from the Inbox."""
    try:
        service = authenticate_gmail()
        #update to make it quicker
        results = service.users().messages().list(userId='me', maxResults=max_results).execute()
        messages = results.get('messages', [])
        
        email_data = []
        if not messages:
            return []

        for msg in messages:
            msg_full = service.users().messages().get(userId='me', id=msg['id']).execute()
            payload = msg_full['payload']
            headers = payload.get('headers', [])
            
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), "No Subject")
            sender = next((h['value'] for h in headers if h['name'] == 'From'), "Unknown Sender")
            body = get_email_body(payload)
        #     headers = [
        #     {'name': 'Subject', 'value': 'Meeting Tomorrow'},
        #     {'name': 'From', 'value': 'john@example.com'},
        #     {'name': 'Date', 'value': '2026-01-16'}
        # ]

        # # This finds the first header where name == 'From'
        # sender = next((h['value'] for h in headers if h['name'] == 'From'), "Unknown Sender")
        # print(sender)  # Output: john@example.com

            # Clean up body (remove excessive whitespace)
            clean_body = " ".join(body.split())[:800] 
            
            email_data.append({
                "id": msg['id'],
                "sender": sender,
                "subject": subject,
                "full_text": f"From: {sender}\nSubject: {subject}\nBody: {clean_body}"
            })
            
        return email_data
    except Exception as e:
        print(f"Gmail Error: {e}")
        return []