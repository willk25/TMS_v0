"""Microsoft 365 email service integration."""
import logging
from typing import List, Dict, Optional
from O365 import Account
from O365.message import Message
from config import Config

logger = logging.getLogger(__name__)


class EmailService:
    """Handles Microsoft 365 email operations."""
    
    def __init__(self):
        """Initialize email service with OAuth2 or password authentication."""
        self.config = Config
        self.account = None
        self.mailbox = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Microsoft 365."""
        try:
            # Try OAuth2 first if credentials are provided
            if self.config.CLIENT_ID and self.config.CLIENT_SECRET:
                credentials = (self.config.CLIENT_ID, self.config.CLIENT_SECRET)
                # OAuth2 with client credentials flow
                if self.config.TENANT_ID:
                    self.account = Account(
                        credentials,
                        auth_flow_type='credentials',
                        tenant_id=self.config.TENANT_ID
                    )
                else:
                    self.account = Account(credentials, auth_flow_type='credentials')
                logger.info("Using OAuth2 authentication")
            # Fall back to basic auth if password is provided
            elif self.config.EMAIL_PASSWORD:
                credentials = (self.config.EMAIL_ADDRESS, self.config.EMAIL_PASSWORD)
                self.account = Account(credentials)
                logger.info("Using basic authentication")
            else:
                raise ValueError("No authentication credentials provided. Set either EMAIL_PASSWORD or OAuth2 credentials (CLIENT_ID, CLIENT_SECRET)")
            
            # Authenticate
            if not self.account.authenticate():
                raise ValueError("Authentication failed - check your credentials")
            
            # Get mailbox
            self.mailbox = self.account.mailbox()
            if not self.mailbox:
                raise ValueError("Failed to access mailbox")
            
            logger.info(f"Successfully authenticated as {self.config.EMAIL_ADDRESS}")
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            raise
    
    def get_unread_emails(self, folder_name: str = 'Inbox') -> List[Dict]:
        """
        Get unread emails from specified folder.
        
        Args:
            folder_name: Name of the folder to check (default: 'Inbox')
            
        Returns:
            List of email dictionaries with 'id', 'subject', 'body', 'sender', 'received'
        """
        try:
            inbox = self.mailbox.inbox_folder()
            if not inbox:
                logger.error("Could not access inbox folder")
                return []
            
            # Get unread messages
            query = inbox.new_query().on_attribute('is_read').equals(False)
            messages = inbox.get_messages(limit=50, query=query)
            
            emails = []
            for message in messages:
                try:
                    email_data = {
                        'id': message.object_id,
                        'subject': message.subject or '',
                        'body': message.body or '',
                        'sender': message.sender.address if message.sender else '',
                        'received': message.received,
                        'message_obj': message  # Keep reference for marking as read
                    }
                    emails.append(email_data)
                except Exception as e:
                    logger.error(f"Error processing email: {e}")
                    continue
            
            logger.info(f"Retrieved {len(emails)} unread emails")
            return emails
        except Exception as e:
            logger.error(f"Error retrieving emails: {e}")
            return []
    
    def mark_as_read(self, message: Message):
        """Mark an email message as read."""
        try:
            message.mark_as_read()
            logger.debug(f"Marked email {message.object_id} as read")
        except Exception as e:
            logger.error(f"Error marking email as read: {e}")
    
    def send_reply(self, original_message: Message, subject: str, body: str) -> bool:
        """
        Send a reply to an email message.
        
        Args:
            original_message: Original message to reply to
            subject: Reply subject line
            body: Reply body text
            
        Returns:
            True if sent successfully, False otherwise
        """
        try:
            reply = original_message.reply()
            reply.subject = subject
            reply.body = body
            reply.send()
            logger.info(f"Sent reply to {original_message.sender.address if original_message.sender else 'unknown'}")
            return True
        except Exception as e:
            logger.error(f"Error sending reply: {e}")
            return False
    
    def send_email(self, to: str, subject: str, body: str) -> bool:
        """
        Send a new email message.
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body
            
        Returns:
            True if sent successfully, False otherwise
        """
        try:
            message = self.mailbox.new_message()
            message.to.add(to)
            message.subject = subject
            message.body = body
            message.send()
            logger.info(f"Sent email to {to}")
            return True
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False
    
    def is_reply_to_sent_email(self, message: Message) -> bool:
        """
        Check if an email is a reply to an email we sent.
        
        Args:
            message: Message to check
            
        Returns:
            True if this is a reply to our sent email
        """
        try:
            # Check if message is a reply (has In-Reply-To header)
            if hasattr(message, 'in_reply_to') and message.in_reply_to:
                return True
            # Check if subject starts with "Re:"
            if message.subject and (message.subject.startswith('Re:') or message.subject.startswith('RE:')):
                return True
            return False
        except Exception as e:
            logger.error(f"Error checking if reply: {e}")
            return False
