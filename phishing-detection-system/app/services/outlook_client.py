"""Outlook REST API integration service."""

import logging
from typing import List, Optional, Dict, Any
import requests
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Outlook API endpoints
OUTLOOK_API_BASE = "https://graph.microsoft.com/v1.0"
OUTLOOK_AUTH_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
OUTLOOK_TOKEN_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/token"

# Outlook API scopes
OUTLOOK_SCOPES = [
    'Mail.Read',
    'Mail.ReadWrite',
    'Mail.Send'
]


class OutlookClient:
    """Outlook REST API client for email integration."""

    def __init__(self, client_id: str = None, client_secret: str = None, 
                 redirect_uri: str = None, token_path: str = None):
        """Initialize Outlook client.
        
        Args:
            client_id: Azure app client ID
            client_secret: Azure app client secret
            redirect_uri: OAuth redirect URI
            token_path: Path to store/retrieve access token
        """
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.token_path = token_path
        self.access_token = None
        self.token_expiry = None

    def authenticate(self, auth_code: str = None) -> bool:
        """Authenticate with Outlook API using OAuth 2.0.
        
        Args:
            auth_code: Authorization code from OAuth flow
            
        Returns:
            bool: True if authentication successful
        """
        try:
            # Try to load existing token
            if self.token_path and not auth_code:
                try:
                    with open(self.token_path, 'r') as f:
                        import json
                        token_data = json.load(f)
                        self.access_token = token_data.get('access_token')
                        expiry_str = token_data.get('expiry')
                        if expiry_str:
                            self.token_expiry = datetime.fromisoformat(expiry_str)
                        
                        # Check if token is still valid
                        if self.access_token and self.token_expiry and \
                           self.token_expiry > datetime.utcnow():
                            logger.info("Using cached Outlook token")
                            return True
                except (FileNotFoundError, json.JSONDecodeError):
                    pass

            # Get new token if needed
            if not auth_code:
                logger.error("Authorization code required for initial authentication")
                return False

            token_data = {
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'code': auth_code,
                'redirect_uri': self.redirect_uri,
                'grant_type': 'authorization_code',
                'scope': ' '.join(OUTLOOK_SCOPES)
            }

            response = requests.post(OUTLOOK_TOKEN_URL, data=token_data)
            response.raise_for_status()

            token_response = response.json()
            self.access_token = token_response.get('access_token')
            expires_in = token_response.get('expires_in', 3600)
            self.token_expiry = datetime.utcnow() + timedelta(seconds=expires_in)

            # Save token
            if self.token_path:
                import json
                with open(self.token_path, 'w') as f:
                    json.dump({
                        'access_token': self.access_token,
                        'expiry': self.token_expiry.isoformat()
                    }, f)

            logger.info("Outlook API authentication successful")
            return True

        except Exception as e:
            logger.error(f"Outlook authentication failed: {str(e)}")
            return False

    def _refresh_token_if_needed(self) -> bool:
        """Refresh access token if expired.
        
        Returns:
            bool: True if token is valid
        """
        if not self.token_expiry or self.token_expiry <= datetime.utcnow():
            logger.warning("Outlook token expired")
            return False
        return True

    def _get_headers(self) -> Dict[str, str]:
        """Get authorization headers for API requests.
        
        Returns:
            Dictionary of headers
        """
        return {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }

    def get_messages(self, filter_query: str = None, top: int = 10) -> List[Dict[str, Any]]:
        """Get email messages from Outlook.
        
        Args:
            filter_query: OData filter query
            top: Maximum number of messages to retrieve
            
        Returns:
            List of message objects
        """
        if not self.access_token or not self._refresh_token_if_needed():
            logger.error("Outlook not authenticated or token expired")
            return []

        try:
            url = f"{OUTLOOK_API_BASE}/me/messages"
            params = {'$top': min(top, 100)}
            
            if filter_query:
                params['$filter'] = filter_query

            response = requests.get(
                url,
                headers=self._get_headers(),
                params=params
            )
            response.raise_for_status()

            messages = response.json().get('value', [])
            logger.info(f"Retrieved {len(messages)} messages from Outlook")
            return messages

        except requests.exceptions.RequestException as e:
            logger.error(f"Outlook API error: {str(e)}")
            return []

    def get_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get full message details.
        
        Args:
            message_id: Outlook message ID
            
        Returns:
            Message object or None if error
        """
        if not self.access_token or not self._refresh_token_if_needed():
            logger.error("Outlook not authenticated or token expired")
            return None

        try:
            url = f"{OUTLOOK_API_BASE}/me/messages/{message_id}"
            response = requests.get(url, headers=self._get_headers())
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get message {message_id}: {str(e)}")
            return None

    def get_message_body(self, message: Dict[str, Any]) -> str:
        """Extract message body from Outlook message.
        
        Args:
            message: Outlook message object
            
        Returns:
            Message body text
        """
        try:
            body = message.get('bodyPreview', '')
            if not body:
                body = message.get('body', {}).get('content', '')
            return body
        except Exception as e:
            logger.error(f"Failed to extract message body: {str(e)}")
            return ""

    def add_category(self, message_id: str, category: str) -> bool:
        """Add category to message.
        
        Args:
            message_id: Outlook message ID
            category: Category name to add
            
        Returns:
            bool: True if successful
        """
        if not self.access_token or not self._refresh_token_if_needed():
            logger.error("Outlook not authenticated or token expired")
            return False

        try:
            url = f"{OUTLOOK_API_BASE}/me/messages/{message_id}"
            data = {'categories': [category]}
            
            response = requests.patch(
                url,
                headers=self._get_headers(),
                json=data
            )
            response.raise_for_status()
            logger.info(f"Added category {category} to message {message_id}")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to add category: {str(e)}")
            return False

    def move_to_junk(self, message_id: str) -> bool:
        """Move message to junk folder.
        
        Args:
            message_id: Outlook message ID
            
        Returns:
            bool: True if successful
        """
        if not self.access_token or not self._refresh_token_if_needed():
            logger.error("Outlook not authenticated or token expired")
            return False

        try:
            url = f"{OUTLOOK_API_BASE}/me/messages/{message_id}/move"
            data = {'destinationId': 'junkemail'}
            
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=data
            )
            response.raise_for_status()
            logger.info(f"Moved message {message_id} to junk")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to move to junk: {str(e)}")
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
        if not self.access_token or not self._refresh_token_if_needed():
            logger.error("Outlook not authenticated or token expired")
            return False

        try:
            url = f"{OUTLOOK_API_BASE}/me/sendMail"
            
            message = {
                'message': {
                    'subject': subject,
                    'body': {
                        'contentType': 'text',
                        'content': body
                    },
                    'toRecipients': [
                        {
                            'emailAddress': {
                                'address': to_email
                            }
                        }
                    ]
                }
            }
            
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=message
            )
            response.raise_for_status()
            logger.info(f"Sent notification to {to_email}")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send notification: {str(e)}")
            return False

    def get_folders(self) -> List[Dict[str, str]]:
        """Get all mail folders.
        
        Returns:
            List of folder objects
        """
        if not self.access_token or not self._refresh_token_if_needed():
            logger.error("Outlook not authenticated or token expired")
            return []

        try:
            url = f"{OUTLOOK_API_BASE}/me/mailFolders"
            response = requests.get(url, headers=self._get_headers())
            response.raise_for_status()
            
            folders = response.json().get('value', [])
            logger.info(f"Retrieved {len(folders)} folders")
            return folders

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get folders: {str(e)}")
            return []

    def handle_rate_limit(self, retry_after: int = 60) -> None:
        """Handle Outlook API rate limiting.
        
        Args:
            retry_after: Seconds to wait before retry
        """
        logger.warning(f"Outlook API rate limit hit. Waiting {retry_after} seconds...")
        import time
        time.sleep(retry_after)
