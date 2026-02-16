# DAT API Setup Guide

## Overview

The system now includes full DAT API integration for automatic load synchronization. This is the **preferred method** for managing loads.

## Getting DAT API Credentials

1. **Contact DAT Support**: Reach out to DAT to request API access
2. **Provide Information**:
   - Your DAT account email: `WillKannegieser@TestCompany983.onmicrosoft.com`
   - Use case: Load synchronization for automated email responses
   - Request API key and secret

3. **DAT API Documentation**: Once you have access, DAT will provide:
   - API endpoint URLs
   - Authentication method (OAuth2 or API key)
   - Available endpoints and data formats

## Configuration

Add to your `.env` file:

```env
# DAT API Configuration
DAT_API_KEY=your_actual_api_key_from_dat
DAT_API_SECRET=your_actual_api_secret_from_dat
DAT_API_BASE_URL=https://api.dat.com
DAT_SYNC_ENABLED=true
DAT_SYNC_INTERVAL=300
```

**Configuration Options:**
- `DAT_API_KEY`: Your DAT API key
- `DAT_API_SECRET`: Your DAT API secret
- `DAT_API_BASE_URL`: DAT API base URL (default: `https://api.dat.com`)
- `DAT_SYNC_ENABLED`: Set to `true` to enable automatic syncing
- `DAT_SYNC_INTERVAL`: Seconds between automatic syncs (default: 300 = 5 minutes)

## How It Works

### Automatic Sync (Bot Mode)

When running `python main.py`, the bot will:
1. Sync loads from DAT API every `DAT_SYNC_INTERVAL` seconds
2. Automatically add new loads posted to DAT
3. Update existing loads if they've changed
4. Continue monitoring emails and responding

### Manual Sync (Web Interface)

1. Start web interface: `cd web && python app.py`
2. Go to http://localhost:5000
3. Click "Sync from DAT" in navigation or on main page
4. Click "Sync Now from DAT"
5. View results: X added, Y updated

### What Gets Synced

The DAT API integration:
- ✅ Fetches all active loads posted by your account
- ✅ Extracts pickup/delivery locations
- ✅ Gets weight, commodity, miles
- ✅ Sets pickup/delivery times if available
- ⚠️ **Pricing**: May need manual adjustment (DAT API may not include your target rates)

## Field Mapping

The system maps DAT API fields to internal format:

| DAT API Field | Internal Field | Notes |
|--------------|---------------|-------|
| `origin` / `pickup` | `pickup_location` | City, State format |
| `destination` / `delivery` | `delivery_location` | City, State format |
| `pickupDate` / `pickupTime` | `pickup_time` | Time requirements |
| `deliveryDate` / `deliveryTime` | `delivery_time` | Delivery requirements |
| `weight` / `weightLbs` | `weight` | Formatted as "X,XXX lbs" |
| `commodity` / `freightDescription` | `commodity` | Type of goods |
| `miles` / `distance` | `trip_miles` | Distance in miles |
| `rate` / `price` | `pricing` | May be 0 if not in API response |

## Adjusting for DAT API Format

The `dat_api.py` file includes field mapping that may need adjustment based on actual DAT API response format. Common adjustments:

1. **Check DAT API Response Format**:
   - Make a test API call
   - Review the JSON response structure
   - Update `convert_dat_load_to_internal()` method if needed

2. **Authentication Method**:
   - DAT may use OAuth2 (current implementation)
   - Or simple API key in headers
   - Update `authenticate()` method if needed

3. **Endpoint URLs**:
   - Update `DAT_API_BASE_URL` if DAT uses different endpoints
   - Adjust endpoint paths in `get_posted_loads()` if needed

## Testing

1. **Test Connection**:
   ```bash
   python -c "from dat_api import DATAPI; from config import Config; api = DATAPI(); print('Connected!' if api.authenticate() else 'Failed')"
   ```

2. **Test Sync**:
   - Use web interface "Sync from DAT" page
   - Check status indicator
   - Review sync results

3. **Check Logs**:
   - Review `carrier_response.log` for sync activity
   - Look for authentication or API errors

## Troubleshooting

**Authentication Fails:**
- Verify API key and secret in `.env`
- Check DAT API base URL
- Ensure DAT API access is enabled for your account
- Review DAT API documentation for authentication method

**No Loads Retrieved:**
- Verify loads are posted to DAT with your account email
- Check API endpoint is correct
- Review API response format matches expectations
- Check logs for API errors

**Loads Not Matching:**
- DAT API may use different ID format
- System matches by ID first, then location
- May need to adjust matching logic in `sync_loads()`

**Pricing Always 0:**
- DAT API may not include target pricing
- Set pricing manually in web interface after sync
- Or adjust `_extract_pricing()` method if DAT includes it

## Next Steps

1. Get DAT API credentials
2. Add to `.env` file
3. Set `DAT_SYNC_ENABLED=true`
4. Test sync via web interface
5. Adjust field mappings if needed based on actual DAT API format
6. Enable automatic sync in bot mode

## Support

If DAT API format differs from expected:
1. Review actual DAT API response
2. Update field mappings in `dat_api.py`
3. Adjust authentication if needed
4. Test and verify sync works correctly
