"""Setup script to help initialize the project."""
import os
import sys
import platform

def find_onedrive_path():
    """Try to find OneDrive path on the system."""
    system = platform.system()
    home = os.path.expanduser('~')
    
    # Common OneDrive paths
    possible_paths = []
    
    if system == 'Darwin':  # macOS
        possible_paths = [
            os.path.join(home, 'Library', 'CloudStorage', 'OneDrive-Personal'),
            os.path.join(home, 'Library', 'CloudStorage', 'OneDrive'),
            os.path.join(home, 'OneDrive'),
        ]
    elif system == 'Windows':
        possible_paths = [
            os.path.join(home, 'OneDrive'),
            os.path.join('C:', 'Users', os.getenv('USERNAME', ''), 'OneDrive'),
        ]
    else:  # Linux or other
        possible_paths = [
            os.path.join(home, 'OneDrive'),
        ]
    
    for path in possible_paths:
        expanded = os.path.expanduser(path)
        if os.path.exists(expanded):
            return expanded
    
    return None

def setup_onedrive_csv():
    """Set up loads.csv in OneDrive."""
    onedrive_path = find_onedrive_path()
    
    if not onedrive_path:
        print("⚠️  OneDrive not found automatically.")
        print("Please manually set CSV_FILE_PATH in .env to your OneDrive location.")
        print("Common locations:")
        print("  macOS: ~/Library/CloudStorage/OneDrive-Personal/carrier_loads/loads.csv")
        print("  Windows: C:\\Users\\YourName\\OneDrive\\carrier_loads\\loads.csv")
        return None
    
    # Create carrier_loads folder in OneDrive
    csv_dir = os.path.join(onedrive_path, 'carrier_loads')
    csv_path = os.path.join(csv_dir, 'loads.csv')
    
    try:
        # Create directory if it doesn't exist
        os.makedirs(csv_dir, exist_ok=True)
        
        # Create CSV file if it doesn't exist
        if not os.path.exists(csv_path):
            csv_content = """id,pickup_location,delivery_location,pickup_time,delivery_time,weight,commodity,pricing,trip_miles,status
load_001,Columbus OH,Lafayette IN,by 1800,tomorrow at 0800 by appointment,35000 lbs,Auto Parts,1000,235,active
"""
            with open(csv_path, 'w') as f:
                f.write(csv_content)
            print(f"✓ Created loads.csv in OneDrive: {csv_path}")
        else:
            print(f"✓ loads.csv already exists in OneDrive: {csv_path}")
        
        return csv_path
    except Exception as e:
        print(f"⚠️  Error setting up OneDrive CSV: {e}")
        return None

def create_env_file(onedrive_csv_path=None):
    """Create .env file from template if it doesn't exist."""
    if os.path.exists('.env'):
        print(".env file already exists.")
        response = input("Do you want to update it? (y/n): ").strip().lower()
        if response != 'y':
            return
    
    print("Creating .env file from template...")
    
    # Use OneDrive path if provided, otherwise use default
    if onedrive_csv_path:
        csv_path = onedrive_csv_path
    else:
        # Default macOS path
        csv_path = os.path.expanduser('~/Library/CloudStorage/OneDrive-Personal/carrier_loads/loads.csv')
    
    env_content = f"""# Microsoft 365 Email Configuration
EMAIL_ADDRESS=WillKannegieser@TestCompany983.onmicrosoft.com
EMAIL_PASSWORD=your_password_here
# Or use OAuth2 credentials
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
TENANT_ID=your_tenant_id_here

# Application Configuration
PRICING_THRESHOLD=200
POLLING_INTERVAL=60
# OneDrive path for loads.csv (edit if needed)
CSV_FILE_PATH={csv_path}

# DAT API Configuration (get credentials from DAT)
DAT_API_KEY=your_dat_api_key_here
DAT_API_SECRET=your_dat_api_secret_here
DAT_API_BASE_URL=https://api.dat.com
DAT_SYNC_ENABLED=false
DAT_SYNC_INTERVAL=300

# Logging
LOG_LEVEL=INFO
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print(".env file created. Please edit it with your email credentials.")

def check_dependencies():
    """Check if required packages are installed."""
    required_packages = ['O365', 'python-dotenv', 'rapidfuzz', 'pandas']
    missing = []
    
    for package in required_packages:
        try:
            __import__(package.lower().replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"Missing packages: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    else:
        print("All required packages are installed.")
        return True

def verify_csv(csv_path):
    """Verify loads.csv exists and has correct structure."""
    if csv_path and os.path.exists(csv_path):
        print(f"✓ loads.csv exists at: {csv_path}")
        print(f"  You can edit this file in Excel from OneDrive.")
    else:
        print(f"⚠️  loads.csv not found at: {csv_path}")
        print("  The bot will create it automatically when it runs.")

def main():
    """Run setup checks."""
    print("="*50)
    print("Carrier Response Generator - Setup")
    print("="*50)
    print()
    
    # Set up OneDrive CSV first
    print("Setting up OneDrive integration...")
    onedrive_csv_path = setup_onedrive_csv()
    print()
    
    # Create .env file with OneDrive path
    create_env_file(onedrive_csv_path)
    print()
    
    if check_dependencies():
        print()
        if onedrive_csv_path:
            verify_csv(onedrive_csv_path)
        print()
        print("="*50)
        print("Setup complete!")
        print("="*50)
        print("\nNext steps:")
        print("1. Edit .env file with your email credentials")
        print(f"2. Edit loads.csv in OneDrive: {onedrive_csv_path or 'See .env for path'}")
        print("   - Open in Excel from OneDrive for best experience")
        print("   - Add your active loads with status='active'")
        print("3. Run: python main.py")
        print()
        if onedrive_csv_path:
            print(f"📁 Your loads.csv is located at:")
            print(f"   {onedrive_csv_path}")
            print(f"\n   Edit it in Excel or OneDrive web interface!")
    else:
        print("\nPlease install missing dependencies first.")
        sys.exit(1)

if __name__ == '__main__':
    main()
