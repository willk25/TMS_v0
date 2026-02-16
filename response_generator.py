"""Generate formatted email responses with load details and pricing."""
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class ResponseGenerator:
    """Generates email responses for carrier inquiries."""
    
    def generate_response(self, load: Dict, original_subject: str) -> Dict[str, str]:
        """
        Generate email response with load details.
        
        Args:
            load: Load dictionary with details
            original_subject: Original email subject line
            
        Returns:
            dict with 'subject' and 'body' keys
        """
        subject = self._generate_subject(original_subject)
        body = self._generate_body(load)
        
        return {
            'subject': subject,
            'body': body
        }
    
    def _generate_subject(self, original_subject: str) -> str:
        """Generate reply subject line."""
        # If original subject starts with "Re:", keep it, otherwise add "Re:"
        if original_subject.startswith('Re:'):
            return original_subject
        elif original_subject.startswith('RE:'):
            return original_subject
        else:
            return f"Re: {original_subject}"
    
    def _generate_body(self, load: Dict) -> str:
        """Generate email body with load details."""
        lines = []
        
        # Pickup information
        pickup_location = load.get('pickup_location', '')
        pickup_time = load.get('pickup_time', '')
        if pickup_location:
            if pickup_time:
                lines.append(f"Pickup: {pickup_location} {pickup_time}")
            else:
                lines.append(f"Pickup: {pickup_location}")
        
        # Delivery information
        delivery_location = load.get('delivery_location', '')
        delivery_time = load.get('delivery_time', '')
        if delivery_location:
            if delivery_time:
                lines.append(f"Deliver to {delivery_location} {delivery_time}")
            else:
                lines.append(f"Deliver to {delivery_location}")
        
        # Weight
        weight = load.get('weight', '')
        if weight:
            lines.append(f"{weight} of {load.get('commodity', '')}")
        elif load.get('commodity'):
            lines.append(f"{load.get('commodity', '')}")
        
        # Pricing (prominent)
        pricing = load.get('pricing', 0)
        if pricing:
            lines.append("")
            lines.append(f"PRICING: ${pricing}")
        
        return "\n".join(lines)
