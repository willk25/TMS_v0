# Web Interface Guide

## Quick Start

1. **Start the web interface:**
   ```bash
   cd web
   python app.py
   ```

2. **Open in browser:**
   Go to http://localhost:5000

## Features

### View All Loads
- See all active loads in a table
- View pickup/delivery locations, pricing, and status
- Quick access to edit or deactivate loads

### Add New Load

**Option 1: Paste from DAT (Fastest)**
1. Click "Add Load"
2. Paste the DAT posting information into the textarea
3. Click "Parse & Fill Form"
4. Review and adjust (especially pricing)
5. Click "Save Load"

**Option 2: Manual Entry**
1. Click "Add Load"
2. Fill in all fields manually
3. Click "Save Load"

### Edit Load
1. Click "Edit" next to any load
2. Modify fields as needed
3. Click "Update Load"

### Deactivate Load
1. Click "Deactivate" next to any load
2. Confirm the action
3. Load status changes to "inactive" (won't be used for matching)

## DAT Paste Format

The parser recognizes common DAT posting formats:

```
Pick Up: Columbus, OH
Drop Off: Lafayette, IN
Trip Miles: 235 mi
Weight: 35,000 lbs
Commodity: Auto Parts
```

Or:

```
Columbus, OH to Lafayette, IN
235 miles
35,000 lbs Auto Parts
```

The parser will extract:
- Pickup and delivery locations
- Trip miles
- Weight
- Commodity
- Pricing (if included)

**Note**: You'll still need to manually set the pricing in most cases, as DAT postings often don't include your target rate.

## Tips

- **Pricing**: Always review and set pricing manually - this is your target rate for carriers
- **Times**: Add pickup/delivery time requirements if needed
- **Status**: Keep loads as "active" to use them for email matching
- **OneDrive Sync**: All changes save to OneDrive automatically

## Troubleshooting

**Can't see loads?**
- Make sure loads have `status=active` in the CSV
- Check that the CSV file path in `.env` is correct

**Parse not working?**
- Try pasting the exact format from DAT
- Manually fill fields if parsing fails
- The parser improves with common formats

**Changes not saving?**
- Check OneDrive sync status
- Verify file permissions
- Check logs for errors
