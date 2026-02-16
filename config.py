"""Configuration management for the email auto-responder."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration."""
    
    # Email Configuration
    EMAIL_ADDRESS = os.getenv('EMAIL_ADDRESS', 'WillKannegieser@TestCompany983.onmicrosoft.com')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD', '')
    CLIENT_ID = os.getenv('CLIENT_ID', '')
    CLIENT_SECRET = os.getenv('CLIENT_SECRET', '')
    TENANT_ID = os.getenv('TENANT_ID', '')
    
    # Application Configuration
    PRICING_THRESHOLD = int(os.getenv('PRICING_THRESHOLD', '200'))
    POLLING_INTERVAL = int(os.getenv('POLLING_INTERVAL', '60'))  # seconds
    # Default to OneDrive location - update CSV_FILE_PATH in .env to your OneDrive path
    # Common paths:
    # macOS: ~/Library/CloudStorage/OneDrive-Personal/carrier_loads/loads.csv
    # Windows: C:\Users\YourName\OneDrive\carrier_loads/loads.csv
    CSV_FILE_PATH = os.getenv('CSV_FILE_PATH', os.path.expanduser('~/Library/CloudStorage/OneDrive-Personal/carrier_loads/loads.csv'))
    
    # DAT API Configuration
    DAT_API_KEY = os.getenv('DAT_API_KEY', '')
    DAT_API_SECRET = os.getenv('DAT_API_SECRET', '')
    DAT_API_BASE_URL = os.getenv('DAT_API_BASE_URL', 'https://api.dat.com')
    DAT_SYNC_ENABLED = os.getenv('DAT_SYNC_ENABLED', 'false').lower() == 'true'
    DAT_SYNC_INTERVAL = int(os.getenv('DAT_SYNC_INTERVAL', '300'))  # seconds (default: 5 minutes)
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    @classmethod
    def validate(cls):
        """Validate that required configuration is present."""
        if not cls.EMAIL_ADDRESS:
            raise ValueError("EMAIL_ADDRESS must be set in environment variables")
        # Either password or OAuth credentials must be provided
        if not cls.EMAIL_PASSWORD and not (cls.CLIENT_ID and cls.CLIENT_SECRET):
            raise ValueError("Either EMAIL_PASSWORD or OAuth credentials (CLIENT_ID, CLIENT_SECRET) must be set")
