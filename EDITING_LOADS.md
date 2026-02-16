# Where to Edit Loads

## Quick Answer

**Edit your loads in OneDrive!**

The `loads.csv` file is stored in your OneDrive folder, so you can edit it directly in Microsoft Excel.

## Location

Your loads file is located at:
- **Path**: Check your `.env` file for `CSV_FILE_PATH`
- **Default macOS**: `~/Library/CloudStorage/OneDrive-Personal/carrier_loads/loads.csv`
- **Default Windows**: `C:\Users\YourName\OneDrive\carrier_loads\loads.csv`

## How to Edit

### Option 1: Microsoft Excel (Recommended)
1. Open OneDrive (web or desktop app)
2. Navigate to `carrier_loads` folder
3. Open `loads.csv` in Excel
4. Edit your loads
5. Save - it syncs automatically!

### Option 2: OneDrive Web Interface
1. Go to onedrive.com
2. Navigate to `carrier_loads` folder
3. Click on `loads.csv`
4. Choose "Open in Excel Online" or download and edit

### Option 3: Direct File Edit
1. Navigate to the OneDrive path on your computer
2. Open `loads.csv` in any text editor or spreadsheet app
3. Make your changes
4. Save

## Adding a New Load

When you post a load to DAT, add it to the CSV:

1. Open `loads.csv` from OneDrive
2. Add a new row with:
   - `id`: Unique identifier (e.g., `load_002`)
   - `pickup_location`: City and state (e.g., `Columbus OH`)
   - `delivery_location`: City and state (e.g., `Lafayette IN`)
   - `pickup_time`: Time requirements (e.g., `by 1800`)
   - `delivery_time`: Delivery requirements (e.g., `tomorrow at 0800 by appointment`)
   - `weight`: Weight description (e.g., `35000 lbs`)
   - `commodity`: Type of goods (e.g., `Auto Parts`)
   - `pricing`: Price in dollars (e.g., `1000`)
   - `trip_miles`: Distance in miles (e.g., `235`)
   - `status`: Set to `active` for active loads

3. Save the file
4. The bot will automatically use it on the next polling cycle (default: every 60 seconds)

## Important Notes

- ✅ Changes sync automatically across devices via OneDrive
- ✅ The bot reads the file every polling cycle (check `POLLING_INTERVAL` in `.env`)
- ✅ Only loads with `status=active` are used for matching
- ✅ Set `status=inactive` or `status=completed` to disable a load
