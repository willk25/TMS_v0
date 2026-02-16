"""Main entry point for email auto-responder."""
import time
import logging
from datetime import datetime
from config import Config
from email_service import EmailService
from parser import EmailParser
from ledger import LoadLedger
from response_generator import ResponseGenerator
from escalation_detector import EscalationDetector
from dat_api import DATAPI

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('carrier_response.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class CarrierResponseBot:
    """Main bot class for handling carrier email responses."""
    
    def __init__(self):
        """Initialize the bot with all required services."""
        try:
            Config.validate()
            self.email_service = EmailService()
            self.parser = EmailParser()
            self.ledger = LoadLedger(Config.CSV_FILE_PATH)
            self.response_generator = ResponseGenerator()
            self.escalation_detector = EscalationDetector(Config.PRICING_THRESHOLD)
            
            # Initialize DAT API if configured
            self.dat_api = None
            if Config.DAT_SYNC_ENABLED and Config.DAT_API_KEY and Config.DAT_API_SECRET:
                try:
                    self.dat_api = DATAPI()
                    if self.dat_api.authenticate():
                        logger.info("DAT API initialized for automatic sync")
                    else:
                        logger.warning("DAT API authentication failed - sync disabled")
                        self.dat_api = None
                except Exception as e:
                    logger.warning(f"Could not initialize DAT API: {e}")
                    self.dat_api = None
            
            logger.info("Carrier Response Bot initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize bot: {e}")
            raise
    
    def process_email(self, email: dict) -> bool:
        """
        Process a single email.
        
        Args:
            email: Email dictionary with 'subject', 'body', 'sender', etc.
            
        Returns:
            True if processed successfully, False otherwise
        """
        try:
            subject = email.get('subject', '')
            body = email.get('body', '')
            sender = email.get('sender', '')
            message_obj = email.get('message_obj')
            
            logger.info(f"Processing email from {sender}: {subject}")
            
            # Check if this is a reply to our sent email (escalation check)
            if message_obj and self.email_service.is_reply_to_sent_email(message_obj):
                return self._handle_reply(email)
            
            # Parse email to extract locations
            locations = self.parser.parse(subject, body)
            
            if not locations.get('pickup') or not locations.get('delivery'):
                logger.warning(f"Could not parse locations from email: {subject}")
                self._log_unmatched_email(email)
                return False
            
            # Find matching load
            load = self.ledger.find_match(locations['pickup'], locations['delivery'])
            
            if not load:
                logger.warning(
                    f"No matching load found for {locations['pickup']} -> {locations['delivery']}"
                )
                self._log_unmatched_email(email)
                return False
            
            # Generate and send response
            response = self.response_generator.generate_response(load, subject)
            
            if message_obj:
                success = self.email_service.send_reply(
                    message_obj,
                    response['subject'],
                    response['body']
                )
                if success:
                    self.email_service.mark_as_read(message_obj)
                    logger.info(f"Sent response for load {load.get('id')} to {sender}")
                    return True
            
            return False
        except Exception as e:
            logger.error(f"Error processing email: {e}")
            return False
    
    def _handle_reply(self, email: dict) -> bool:
        """
        Handle a reply to our sent email (check for escalation).
        
        Args:
            email: Email dictionary
            
        Returns:
            True if handled, False otherwise
        """
        try:
            body = email.get('body', '')
            subject = email.get('subject', '')
            
            # Try to find the original load from subject or conversation
            # Parse locations to find matching load
            locations = self.parser.parse(subject, body)
            original_pricing = None
            
            if locations.get('pickup') and locations.get('delivery'):
                load = self.ledger.find_match(locations['pickup'], locations['delivery'])
                if load:
                    original_pricing = load.get('pricing', 0)
            
            # Extract pricing from reply
            carrier_pricing = self.parser.extract_pricing(body)
            
            if carrier_pricing and original_pricing:
                # Check if should escalate
                if self.escalation_detector.should_escalate(body, original_pricing):
                    logger.warning(
                        f"ESCALATION: Carrier {email.get('sender')} quoted ${carrier_pricing}, "
                        f"original was ${original_pricing} (within ${Config.PRICING_THRESHOLD})"
                    )
                    self._log_escalation_candidate(email, carrier_pricing, original_pricing)
                else:
                    logger.info(
                        f"Carrier {email.get('sender')} replied with ${carrier_pricing}, "
                        f"original was ${original_pricing} (outside threshold)"
                    )
            elif carrier_pricing:
                logger.info(f"Carrier replied with pricing: ${carrier_pricing} (no original pricing found for comparison)")
            
            # Mark as read
            message_obj = email.get('message_obj')
            if message_obj:
                self.email_service.mark_as_read(message_obj)
            
            return True
        except Exception as e:
            logger.error(f"Error handling reply: {e}")
            return False
    
    def _log_unmatched_email(self, email: dict):
        """Log an email that couldn't be matched to a load."""
        logger.warning(
            f"UNMATCHED EMAIL - From: {email.get('sender')}, "
            f"Subject: {email.get('subject')}"
        )
        # Could write to a separate log file or database
    
    def _log_escalation_candidate(self, email: dict, carrier_pricing: float, original_pricing: float):
        """Log an email that should be reviewed for escalation."""
        difference = abs(original_pricing - carrier_pricing)
        logger.warning(
            f"ESCALATION CANDIDATE - From: {email.get('sender')}, "
            f"Subject: {email.get('subject')}, "
            f"Carrier Pricing: ${carrier_pricing}, "
            f"Original Pricing: ${original_pricing}, "
            f"Difference: ${difference}"
        )
        # Could write to a separate escalation queue file or database
    
    def run(self):
        """Main monitoring loop."""
        logger.info("Starting email monitoring loop...")
        
        # Track last DAT sync time
        last_dat_sync = 0
        
        while True:
            try:
                # Periodic DAT sync if enabled
                if self.dat_api and Config.DAT_SYNC_ENABLED:
                    current_time = time.time()
                    if current_time - last_dat_sync >= Config.DAT_SYNC_INTERVAL:
                        logger.info("Performing automatic DAT sync...")
                        try:
                            results = self.dat_api.sync_loads(self.ledger)
                            logger.info(
                                f"DAT sync complete: {results['added']} added, "
                                f"{results['updated']} updated"
                            )
                            if results['errors']:
                                for error in results['errors']:
                                    logger.warning(f"DAT sync error: {error}")
                        except Exception as e:
                            logger.error(f"Error during DAT sync: {e}")
                        last_dat_sync = current_time
                
                # Get unread emails
                emails = self.email_service.get_unread_emails()
                
                if emails:
                    logger.info(f"Found {len(emails)} unread emails")
                    for email in emails:
                        self.process_email(email)
                
                # Wait before next check
                time.sleep(Config.POLLING_INTERVAL)
                
            except KeyboardInterrupt:
                logger.info("Received interrupt signal, shutting down...")
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(Config.POLLING_INTERVAL)


def main():
    """Main entry point."""
    try:
        bot = CarrierResponseBot()
        bot.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise


if __name__ == '__main__':
    main()
