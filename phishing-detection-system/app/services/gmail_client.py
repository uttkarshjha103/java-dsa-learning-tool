"""Gmail API integration service."""

import base64
import logging
from typing import List, Optional, Dict, Any
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.auth.oauthlib.flow import InstalledAppFlow
from google.api_core.exceptions import GoogleAPIError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# Gmail API scopes
GMAIL_SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.send'
]


class GmailClient:
    """Gmail API client for email integration."""

    def __init__(self, credentials_path: str = None, token_path: str = None):
        """Initialize Gmail client.
        
        Args:
            credentials_path: Path to OAuth 2.0 credentials JSON file
            token_path: Path to store/retrieve access token
        """
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = None
        self.credentials = None

    def authenticate(self) -> bool:
        """Authenticate with Gmail API using OAuth 2.0.
        
        Returns:
            bool: True if authentication successful, False otherwise
        """
        try:
            # Try to load existing token
            if self.token_path:
                try:
                    self.credentials = Credentials.from_authorized_user_file(
                        self.token_path, GMAIL_SCOPES
                    )
                except FileNotFoundError:
                    self.credentials = None

            # If no valid credentials, create new ones
            if not self.credentials or not self.credentials.valid:
                if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                    self.credentials.refresh(Request())
                else:
                    if not self.credentials_path:
                        logger.error("Credentials path required for initial authentication")
                        return False
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_path, GMAIL_SCOPES
                    )
                    self.credentials = flow.run_local_server(port=0)

                # Save token for future use
                if self.token_path:
                    with open(self.token_path, 'w') as token_file:
                        token_file.write(self.credentials.to_json())

            self.service = build('gmail', 'v1', credentials=self.credentials)
            logger.info("Gmail API authentication successful")
            return True

        except Exception as e:
            logger.error(f"Gmail authentication failed: {str(e)}")
            return False

    def get_messages(self, query: str = None, max_results: int = 10) -> List[Dict[str, Any]]:
        """Get email messages from Gmail.
        
        Args:
            query: Gmail search query (e.g., 'from:sender@example.com')
            max_results: Maximum number of messages to retrieve
            
        Returns:
            List of message metadata
        """
        if not self.service:
            logger.error("Gmail service not authenticated")
            return []

        try:
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=min(max_results, 100)
            ).execute()

            messages = results.get('messages', [])
            logger.info(f"Retrieved {len(messages)} messages from Gmail")
            return messages

        except HttpError as e:
            logger.error(f"Gmail API error: {str(e)}")
            return []

    def get_message_full(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get full message details including headers and body.
        
        Args:
            message_id: Gmail message ID
            
        Returns:
            Full message object or None if error
        """
        if not self.service:
            logger.error("Gmail service not authenticated")
            return None

        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            return message

        except HttpError as e:
            logger.error(f"Failed to get message {message_id}: {str(e)}")
            return None

    def get_message_body(self, message: Dict[str, Any]) -> str:
        """Extract message body from Gmail message object.
        
        Args:
            message: Gmail message object
            
        Returns:
            Message body text
        """
        try:
            payload = message.get('payload', {})
            
            # Check for plain text part
            if 'parts' in payload:
                for part in payload['parts']:
                    if part['mimeType'] == 'text/plain':
                        data = part.get('body', {}).get('data', '')
                        if data:
                            return base64.urlsafe_b64decode(data).decode('utf-8')
            
            # Fallback to main body
            data = payload.get('body', {}).get('data', '')
            if data:
                return base64.urlsafe_b64decode(data).decode('utf-8')
            
            return ""

        except Exception as e:
            logger.error(f"Failed to extract message body: {str(e)}")
            return ""

    def get_message_headers(self, message: Dict[str, Any]) -> Dict[str, str]:
        """Extract headers from Gmail message.
        
        Args:
            message: Gmail message object
            
        Returns:
            Dictionary of headers
        """
        headers = {}
        try:
            header_list = message.get('payload', {}).get('headers', [])
            for header in header_list:
                headers[header['name']] = header['value']
        except Exception as e:
            logger.error(f"Failed to extract headers: {str(e)}")
        
        return headers

    def add_label(self, message_id: str, label_id: str) -> bool:
        """Add label to message.
        
        Args:
            message_id: Gmail message ID
            label_id: Label ID to add
            
        Returns:
            bool: True if successful
        """
        if not self.service:
            logger.error("Gmail service not authenticated")
            return False

        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'addLabelIds': [label_id]}
            ).execute()
            logger.info(f"Added label {label_id} to message {message_id}")
            return True

        except HttpError as e:
            logger.error(f"Failed to add label: {str(e)}")
            return False

    def mark_as_spam(self, message_id: str) -> bool:
        """Mark message as spam.
        
        Args:
            message_id: Gmail message ID
            
        Returns:
            bool: True if successful
        """
        if not self.service:
            logger.error("Gmail service not authenticated")
            return False

        try:
            # Add to Spam label and remove from Inbox
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={
                    'addLabelIds': ['SPAM'],
                    'removeLabelIds': ['INBOX']
                }
            ).execute()
            logger.info(f"Marked message {message_id} as spam")
            return True

        except HttpError as e:
            logger.error(f"Failed to mark as spam: {str(e)}")
            return False

    def send_notification(self, to_email: str, subject: str, body: str) -> bool:
        """Send email notification.
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body: Email body
            
        Returns:
            bool: True if successful
        """
        if not self.service:
            logger.error("Gmail service not authenticated")
            return False

        try:
            message = MIMEText(body)
            message['to'] = to_email
            message['subject'] = subject
            
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
            
            self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            logger.info(f"Sent notification to {to_email}")
            return True

        except HttpError as e:
            logger.error(f"Failed to send notification: {str(e)}")
            return False

    def get_labels(self) -> List[Dict[str, str]]:
        """Get all labels in Gmail account.
        
        Returns:
            List of label objects
        """
        if not self.service:
            logger.error("Gmail service not authenticated")
            return []

        try:
            results = self.service.users().labels().list(userId='me').execute()
            labels = results.get('labels', [])
            logger.info(f"Retrieved {len(labels)} labels")
            return labels

        except HttpError as e:
            logger.error(f"Failed to get labels: {str(e)}")
            return []

    def create_label(self, label_name: str) -> Optional[str]:
        """Create a new label.
        
        Args:
            label_name: Name of the label to create
            
        Returns:
            Label ID or None if error
        """
        if not self.service:
            logger.error("Gmail service not authenticated")
            return None

        try:
            label_body = {
                'name': label_name,
                'labelListVisibility': 'labelShow',
                'messageListVisibility': 'show'
            }
            
            created_label = self.service.users().labels().create(
                userId='me',
                body=label_body
            ).execute()
            
            logger.info(f"Created label: {label_name}")
            return created_label['id']

        except HttpError as e:
            logger.error(f"Failed to create label: {str(e)}")
            return None

    def handle_rate_limit(self, retry_after: int = 60) -> None:
        """Handle Gmail API rate limiting.
        
        Args:
            retry_after: Seconds to wait before retry
        """
        logger.warning(f"Gmail API rate limit hit. Waiting {retry_after} seconds...")
        import time
        time.sleep(retry_after)
