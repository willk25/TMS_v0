"""DAT API integration for automatic load synchronization."""
import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime
from config import Config

logger = logging.getLogger(__name__)


class DATAPI:
    """Client for DAT API integration."""
    
    def __init__(self, api_key: str = None, api_secret: str = None, base_url: str = None):
        """
        Initialize DAT API client.
        
        Args:
            api_key: DAT API key
            api_secret: DAT API secret
            base_url: DAT API base URL (defaults to production)
        """
        self.api_key = api_key or Config.DAT_API_KEY
        self.api_secret = api_secret or Config.DAT_API_SECRET
        self.base_url = base_url or Config.DAT_API_BASE_URL or 'https://api.dat.com'
        self.access_token = None
        self.token_expires = None
    
    def authenticate(self) -> bool:
        """
        Authenticate with DAT API and get access token.
        
        Returns:
            True if authentication successful
        """
        try:
            # DAT API typically uses OAuth2 or API key authentication
            # Adjust endpoint based on actual DAT API documentation
            auth_url = f"{self.base_url}/oauth/token"
            
            auth_data = {
                'grant_type': 'client_credentials',
                'client_id': self.api_key,
                'client_secret': self.api_secret
            }
            
            response = requests.post(auth_url, data=auth_data, timeout=10)
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data.get('access_token')
            expires_in = token_data.get('expires_in', 3600)
            
            # Set expiration time
            from time import time
            self.token_expires = time() + expires_in - 60  # 1 minute buffer
            
            logger.info("Successfully authenticated with DAT API")
            return True
            
        except requests.exceptions.RequestException as e:
            logger.error(f"DAT API authentication failed: {e}")
            # Fallback: try API key in header (some APIs use this)
            if self.api_key:
                self.access_token = self.api_key
                logger.info("Using API key authentication")
                return True
            return False
        except Exception as e:
            logger.error(f"Unexpected error during DAT API authentication: {e}")
            return False
    
    def _ensure_authenticated(self):
        """Ensure we have a valid access token."""
        from time import time
        if not self.access_token or (self.token_expires and time() > self.token_expires):
            self.authenticate()
    
    def _get_headers(self) -> Dict:
        """Get headers for API requests."""
        self._ensure_authenticated()
        if self.access_token:
            return {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
        return {
            'X-API-Key': self.api_key,
            'Content-Type': 'application/json'
        }
    
    def get_posted_loads(self, account_email: str = None, limit: int = 100) -> List[Dict]:
        """
        Get loads posted to DAT by the account.
        
        Args:
            account_email: Email address of the account (defaults to config)
            limit: Maximum number of loads to retrieve
            
        Returns:
            List of load dictionaries from DAT
        """
        if not account_email:
            account_email = Config.EMAIL_ADDRESS
        
        try:
            self._ensure_authenticated()
            
            # DAT API endpoint for posted loads
            # Adjust endpoint based on actual DAT API documentation
            endpoint = f"{self.base_url}/v1/loads/posted"
            
            params = {
                'email': account_email,
                'status': 'active',  # Only get active loads
                'limit': limit
            }
            
            response = requests.get(
                endpoint,
                headers=self._get_headers(),
                params=params,
                timeout=30
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Handle different response formats
            if isinstance(data, list):
                loads = data
            elif isinstance(data, dict):
                loads = data.get('loads', data.get('data', []))
            else:
                loads = []
            
            logger.info(f"Retrieved {len(loads)} loads from DAT API")
            return loads
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching loads from DAT API: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error fetching DAT loads: {e}")
            return []
    
    def get_load_details(self, load_id: str) -> Optional[Dict]:
        """
        Get detailed information for a specific load.
        
        Args:
            load_id: DAT load ID
            
        Returns:
            Load dictionary or None if not found
        """
        try:
            self._ensure_authenticated()
            
            endpoint = f"{self.base_url}/v1/loads/{load_id}"
            
            response = requests.get(
                endpoint,
                headers=self._get_headers(),
                timeout=10
            )
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching load {load_id} from DAT API: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching DAT load: {e}")
            return None
    
    def convert_dat_load_to_internal(self, dat_load: Dict) -> Dict:
        """
        Convert DAT API load format to internal format.
        
        Args:
            dat_load: Load dictionary from DAT API
            
        Returns:
            Internal load format dictionary
        """
        # DAT API field mapping - adjust based on actual DAT API response format
        # Common field names in DAT API:
        internal_load = {
            'id': dat_load.get('id') or dat_load.get('loadId') or f"dat_{dat_load.get('loadNumber', '')}",
            'pickup_location': self._format_location(
                dat_load.get('origin') or dat_load.get('pickup') or dat_load.get('pickupLocation')
            ),
            'delivery_location': self._format_location(
                dat_load.get('destination') or dat_load.get('delivery') or dat_load.get('deliveryLocation')
            ),
            'pickup_time': dat_load.get('pickupDate') or dat_load.get('pickupTime') or dat_load.get('pickupBy') or '',
            'delivery_time': dat_load.get('deliveryDate') or dat_load.get('deliveryTime') or dat_load.get('deliveryBy') or '',
            'weight': self._format_weight(dat_load.get('weight') or dat_load.get('weightLbs')),
            'commodity': dat_load.get('commodity') or dat_load.get('freightDescription') or '',
            'pricing': self._extract_pricing(dat_load),
            'trip_miles': self._extract_miles(dat_load),
            'status': 'active'
        }
        
        # Generate ID if not present
        if not internal_load['id'] or internal_load['id'].startswith('dat_') and 'dat_' in internal_load['id']:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            internal_load['id'] = f"dat_{timestamp}"
        
        return internal_load
    
    def _format_location(self, location_data) -> str:
        """Format location data from DAT API to string."""
        if not location_data:
            return ''
        
        if isinstance(location_data, str):
            return location_data
        
        if isinstance(location_data, dict):
            city = location_data.get('city', '')
            state = location_data.get('state', '')
            if city and state:
                return f"{city}, {state}"
            elif city:
                return city
            elif state:
                return state
        
        return str(location_data)
    
    def _format_weight(self, weight_data) -> str:
        """Format weight data from DAT API."""
        if not weight_data:
            return ''
        
        if isinstance(weight_data, (int, float)):
            return f"{int(weight_data):,} lbs"
        
        if isinstance(weight_data, str):
            if 'lbs' in weight_data.lower() or 'pounds' in weight_data.lower():
                return weight_data
            try:
                weight_num = float(weight_data)
                return f"{int(weight_num):,} lbs"
            except ValueError:
                return weight_data
        
        return str(weight_data)
    
    def _extract_pricing(self, dat_load: Dict) -> int:
        """Extract pricing from DAT load data."""
        # DAT may not include your target pricing in the API response
        # This would be your internal rate, not what's posted
        pricing = dat_load.get('rate') or dat_load.get('price') or dat_load.get('targetRate')
        
        if pricing:
            try:
                return int(float(pricing))
            except (ValueError, TypeError):
                pass
        
        return 0  # Will need to be set manually
    
    def _extract_miles(self, dat_load: Dict) -> int:
        """Extract trip miles from DAT load data."""
        miles = dat_load.get('miles') or dat_load.get('distance') or dat_load.get('tripMiles')
        
        if miles:
            try:
                return int(float(miles))
            except (ValueError, TypeError):
                pass
        
        return 0
    
    def sync_loads(self, ledger, account_email: str = None) -> Dict:
        """
        Sync loads from DAT API to the ledger.
        
        Args:
            ledger: LoadLedger instance
            account_email: Email address to filter loads
            
        Returns:
            Dictionary with sync results
        """
        results = {
            'success': False,
            'loaded': 0,
            'added': 0,
            'updated': 0,
            'errors': []
        }
        
        try:
            dat_loads = self.get_posted_loads(account_email)
            
            if not dat_loads:
                results['errors'].append('No loads retrieved from DAT API')
                return results
            
            results['loaded'] = len(dat_loads)
            
            # Get existing loads to check for updates
            existing_loads = {}
            all_loads = ledger.load_all()
            for load in all_loads:
                # Match by DAT ID or location
                existing_loads[load.get('id', '')] = load
            
            for dat_load in dat_loads:
                try:
                    internal_load = self.convert_dat_load_to_internal(dat_load)
                    
                    # Check if load already exists
                    load_id = internal_load['id']
                    
                    if load_id in existing_loads:
                        # Update existing load
                        if ledger.update_load(load_id, internal_load):
                            results['updated'] += 1
                    else:
                        # Add new load
                        if ledger.add_load(internal_load):
                            results['added'] += 1
                            
                except Exception as e:
                    error_msg = f"Error processing DAT load {dat_load.get('id', 'unknown')}: {e}"
                    logger.error(error_msg)
                    results['errors'].append(error_msg)
            
            results['success'] = True
            logger.info(f"Sync complete: {results['added']} added, {results['updated']} updated")
            
        except Exception as e:
            error_msg = f"Error during DAT sync: {e}"
            logger.error(error_msg)
            results['errors'].append(error_msg)
        
        return results
