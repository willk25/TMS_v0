"""Email body parsing to extract pickup and delivery locations."""
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class EmailParser:
    """Parses email bodies to extract load inquiry information."""
    
    # Patterns for pickup location
    PICKUP_PATTERNS = [
        r'pick\s*up[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
        r'pickup[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
        r'from[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
        r'origin[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
    ]
    
    # Patterns for delivery location
    DELIVERY_PATTERNS = [
        r'drop\s*off[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
        r'dropoff[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
        r'deliver[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
        r'delivery[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
        r'to[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
        r'destination[:\s]+([^,\n]+(?:,\s*[A-Z]{2})?)',
    ]
    
    # Pattern for subject line (e.g., "Columbus, OH to Lafayette, IN for 02/10")
    SUBJECT_PATTERN = r'([^,\n]+(?:,\s*[A-Z]{2})?)\s+to\s+([^,\n]+(?:,\s*[A-Z]{2})?)'
    
    def parse(self, subject: str, body: str) -> dict:
        """
        Parse email subject and body to extract pickup and delivery locations.
        
        Returns:
            dict with 'pickup' and 'delivery' keys, or None if not found
        """
        result = {
            'pickup': None,
            'delivery': None
        }
        
        # Try parsing from subject first (often more structured)
        subject_match = self._parse_subject(subject)
        if subject_match:
            result['pickup'] = subject_match['pickup']
            result['delivery'] = subject_match['delivery']
            logger.info(f"Parsed locations from subject: {result['pickup']} -> {result['delivery']}")
            return result
        
        # Parse from body
        body_result = self._parse_body(body)
        if body_result['pickup'] and body_result['delivery']:
            result = body_result
            logger.info(f"Parsed locations from body: {result['pickup']} -> {result['delivery']}")
            return result
        
        # If we only got one location from body, try to get the other from subject
        if body_result['pickup'] and not body_result['delivery']:
            if subject_match and subject_match.get('delivery'):
                result['pickup'] = body_result['pickup']
                result['delivery'] = subject_match['delivery']
                return result
        
        if body_result['delivery'] and not body_result['pickup']:
            if subject_match and subject_match.get('pickup'):
                result['pickup'] = subject_match['pickup']
                result['delivery'] = body_result['delivery']
                return result
        
        logger.warning("Could not parse pickup and delivery locations from email")
        return result
    
    def _parse_subject(self, subject: str) -> Optional[dict]:
        """Parse locations from email subject line."""
        if not subject:
            return None
        
        match = re.search(self.SUBJECT_PATTERN, subject, re.IGNORECASE)
        if match:
            return {
                'pickup': match.group(1).strip(),
                'delivery': match.group(2).strip()
            }
        return None
    
    def _parse_body(self, body: str) -> dict:
        """Parse locations from email body."""
        result = {
            'pickup': None,
            'delivery': None
        }
        
        if not body:
            return result
        
        # Try pickup patterns
        for pattern in self.PICKUP_PATTERNS:
            match = re.search(pattern, body, re.IGNORECASE)
            if match:
                result['pickup'] = match.group(1).strip()
                break
        
        # Try delivery patterns
        for pattern in self.DELIVERY_PATTERNS:
            match = re.search(pattern, body, re.IGNORECASE)
            if match:
                result['delivery'] = match.group(1).strip()
                break
        
        return result
    
    def extract_pricing(self, text: str) -> Optional[float]:
        """
        Extract pricing from text (for escalation detection).
        Looks for dollar amounts like $1000, $1,000, 1000 dollars, etc.
        """
        if not text:
            return None
        
        # Pattern for dollar amounts
        patterns = [
            r'\$[\d,]+\.?\d*',  # $1000, $1,000, $1000.50
            r'[\d,]+\.?\d*\s*dollars?',  # 1000 dollars, 1,000 dollars
            r'[\d,]+\.?\d*\s*\$',  # 1000$, 1,000$
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                # Take the first match and extract number
                amount_str = matches[0].replace('$', '').replace(',', '').replace('dollars', '').replace('dollar', '').strip()
                try:
                    return float(amount_str)
                except ValueError:
                    continue
        
        return None
