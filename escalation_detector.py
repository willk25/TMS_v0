"""Detect when carrier responses are within pricing threshold for escalation."""
import logging
from typing import Dict, Optional
from parser import EmailParser

logger = logging.getLogger(__name__)


class EscalationDetector:
    """Detects carrier responses that should be escalated."""
    
    def __init__(self, threshold: int = 200):
        """
        Initialize escalation detector.
        
        Args:
            threshold: Price difference threshold in dollars (default: 200)
        """
        self.threshold = threshold
        self.parser = EmailParser()
    
    def should_escalate(self, email_body: str, original_pricing: float) -> bool:
        """
        Check if a carrier response should be escalated.
        
        Args:
            email_body: Body of the carrier's response email
            original_pricing: Original pricing quoted in our response
            
        Returns:
            True if within threshold, False otherwise
        """
        carrier_pricing = self.parser.extract_pricing(email_body)
        
        if carrier_pricing is None:
            logger.debug("No pricing found in carrier response")
            return False
        
        difference = abs(original_pricing - carrier_pricing)
        
        if difference <= self.threshold:
            logger.info(
                f"Escalation detected: Carrier quoted ${carrier_pricing}, "
                f"original was ${original_pricing}, difference: ${difference}"
            )
            return True
        
        logger.debug(
            f"Not escalated: Carrier quoted ${carrier_pricing}, "
            f"original was ${original_pricing}, difference: ${difference}"
        )
        return False
    
    def get_pricing_info(self, email_body: str) -> Optional[Dict]:
        """
        Extract pricing information from email body.
        
        Returns:
            dict with 'pricing' key, or None if not found
        """
        pricing = self.parser.extract_pricing(email_body)
        if pricing is not None:
            return {'pricing': pricing}
        return None
