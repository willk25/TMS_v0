# Carrier Response Generator

Automated email responder for trucking carrier load inquiries. Monitors Microsoft 365 inbox, parses carrier inquiries, matches them to load details, and sends automated responses with pricing.

## Features

- **Automated Email Monitoring**: Continuously monitors inbox for new carrier inquiries
- **Smart Location Parsing**: Extracts pickup and delivery locations from email body/subject
- **Load Matching**: Fuzzy matches carrier inquiries to active loads in CSV ledger
- **Automated Responses**: Generates formatted replies with load details and pricing
- **Escalation Detection**: Flags carrier responses within $200 of quoted pricing for manual review

## Setup

### Prerequisites

- Python 3.8+
- Microsoft 365 account with email access
- OAuth2 credentials OR email password for authentication

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd carrier_response_generator
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables:
```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```env
EMAIL_ADDRESS=WillKannegieser@TestCompany983.onmicrosoft.com
EMAIL_PASSWORD=your_password_here
# OR use OAuth2
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
TENANT_ID=your_tenant_id_here

PRICING_THRESHOLD=200
POLLING_INTERVAL=60
# Set this to your OneDrive path where loads.csv will be stored
# macOS example: ~/Library/CloudStorage/OneDrive-Personal/carrier_loads/loads.csv
# Windows example: C:\Users\YourName\OneDrive\carrier_loads\loads.csv
CSV_FILE_PATH=~/Library/CloudStorage/OneDrive-Personal/carrier_loads/loads.csv

# DAT API Configuration (get credentials from DAT - see DAT_API_SETUP.md)
DAT_API_KEY=your_dat_api_key_here
DAT_API_SECRET=your_dat_api_secret_here
DAT_API_BASE_URL=https://api.dat.com
DAT_SYNC_ENABLED=true
DAT_SYNC_INTERVAL=300
```

### OAuth2 Setup (Recommended)

For better security, use OAuth2 instead of password authentication:

1. Register an application in Azure AD
2. Get Client ID, Client Secret, and Tenant ID
3. Add these to your `.env` file

**Note:** The O365 library API may vary by version. If you encounter authentication or API errors, check the [O365 library documentation](https://github.com/O365/python-o365) for your specific version. You may need to adjust method calls in `email_service.py` based on your library version.

## Usage

### Managing Loads

**Loads are stored in OneDrive** for easy editing with Microsoft Excel and automatic syncing across devices.

**Where to edit loads:**
1. The `loads.csv` file is stored in your OneDrive (path configured in `.env` as `CSV_FILE_PATH`)
2. **Edit directly in Excel**: Open the file from OneDrive in Microsoft Excel
3. **Edit in OneDrive web**: Access via OneDrive web interface
4. Changes sync automatically - the bot will pick up updates on the next polling cycle

**Default OneDrive location:**
- **macOS**: `~/Library/CloudStorage/OneDrive-Personal/carrier_loads/loads.csv`
- **Windows**: `C:\Users\YourName\OneDrive\carrier_loads\loads.csv`

**To set a custom location:**
1. Create a folder in your OneDrive (e.g., `carrier_loads`)
2. Place `loads.csv` in that folder
3. Update `CSV_FILE_PATH` in your `.env` file with the full path

**Note:** The bot will automatically create the CSV file with headers if it doesn't exist at the specified path.

**CSV Format:**
```csv
id,pickup_location,delivery_location,pickup_time,delivery_time,weight,commodity,pricing,trip_miles,status
load_001,Columbus OH,Lafayette IN,by 1800,tomorrow at 0800 by appointment,35000 lbs,Auto Parts,1000,235,active
```

**Fields:**
- `id`: Unique identifier for the load
- `pickup_location`: Pickup city and state (e.g., "Columbus OH")
- `delivery_location`: Delivery city and state (e.g., "Lafayette IN")
- `pickup_time`: Pickup time requirements (e.g., "by 1800")
- `delivery_time`: Delivery time requirements (e.g., "tomorrow at 0800 by appointment")
- `weight`: Weight and commodity description (e.g., "35000 lbs")
- `commodity`: Type of goods (e.g., "Auto Parts")
- `pricing`: Price in dollars (integer, e.g., 1000)
- `trip_miles`: Trip distance in miles
- `status`: Load status (use "active" for active loads)

### Running the Bot

**First-time setup:**
```bash
python setup.py
```

This will:
- Create `.env` file template
- Check for required dependencies
- Set up `loads.csv` in OneDrive

**Start the web interface (Recommended):**
```bash
cd web
python app.py
```

Then open http://localhost:5000 in your browser to:
- View all active loads
- Add new loads by pasting DAT posting info
- Edit existing loads
- Adjust pricing and locations

**Start the email monitoring bot:**
```bash
python main.py
```

The bot runs continuously, monitoring your inbox and sending automated responses.

**Test the parser:**
```bash
python test_parser.py
```

The bot will:
1. Monitor your inbox for new carrier emails
2. Parse pickup/delivery locations from emails
3. Match to active loads in CSV
4. Send automated responses with load details and pricing
5. Flag escalations when carriers respond within $200

### Adding Loads from DAT

**Option 1: Web Interface (Recommended)**
1. Start the web interface: `cd web && python app.py`
2. Go to http://localhost:5000
3. Click "Add Load"
4. Paste the DAT posting information into the "Paste DAT Posting" textarea
5. Click "Parse & Fill Form" - it will auto-populate fields
6. Review and adjust pricing/locations as needed
7. Click "Save Load"

**Option 2: Direct CSV Edit**
1. Copy load details from DAT posting interface
2. Open `loads.csv` from your OneDrive folder in Excel
3. Add a new row with the load information
4. Set status to "active"
5. Save the file (it will sync to OneDrive automatically)
6. The bot will automatically use this load for matching on the next polling cycle

**DAT API Integration (Preferred)**: See [DAT_API_SETUP.md](DAT_API_SETUP.md) for setup instructions. Once configured, loads automatically sync from DAT API - no manual entry needed!

## Email Response Format

When a carrier inquires about a load, they receive an automated response like:

```
Pickup: Columbus, OH by 1800
Deliver to Lafayette, IN tomorrow at 0800 by appointment
35,000 lbs of Auto Parts

PRICING: $1000
```

## Escalation Detection

When a carrier replies with pricing within $200 of your quoted price, the email is flagged in the logs for manual review. Check `carrier_response.log` for escalation candidates.

## Logging

Logs are written to:
- Console output
- `carrier_response.log` file

Log levels can be configured in `.env`:
```env
LOG_LEVEL=INFO  # Options: DEBUG, INFO, WARNING, ERROR
```

## Troubleshooting

### Authentication Issues

- Verify your email credentials in `.env`
- For OAuth2, ensure Client ID, Secret, and Tenant ID are correct
- Check that your account has proper permissions

### No Matches Found

- Verify load locations in CSV match carrier inquiry format
- Check that loads have `status=active`
- Review logs for parsing details

### Emails Not Sending

- Verify email service authentication
- Check Microsoft 365 account permissions
- Review error logs for specific issues

## Future Enhancements

- Web interface for load management (Phase 2)
- DAT API integration for automatic load import
- Database backend for better scalability
- Email response history tracking
- Escalation queue dashboard

## License

[Your License Here]
