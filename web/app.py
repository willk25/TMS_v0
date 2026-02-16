"""Web interface for managing carrier loads."""
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import os
import sys
import logging
from datetime import datetime

# Add parent directory to path to import modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ledger import LoadLedger
from config import Config
from parser import EmailParser
from dat_api import DATAPI

logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# Initialize ledger
ledger = LoadLedger(Config.CSV_FILE_PATH)
parser = EmailParser()

# Initialize DAT API if configured
dat_api = None
if Config.DAT_API_KEY and Config.DAT_API_SECRET:
    try:
        dat_api = DATAPI()
        if dat_api.authenticate():
            logger.info("DAT API initialized successfully")
        else:
            logger.warning("DAT API authentication failed - check credentials")
            dat_api = None
    except Exception as e:
        logger.error(f"Error initializing DAT API: {e}")
        dat_api = None


@app.route('/')
def index():
    """Main page showing all loads."""
    loads = ledger.load_all()
    return render_template('index.html', loads=loads)


@app.route('/add', methods=['GET', 'POST'])
def add_load():
    """Add a new load - supports both form submission and DAT paste."""
    if request.method == 'POST':
        # Handle form submission
        load_data = {
            'id': request.form.get('id') or f"load_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'pickup_location': request.form.get('pickup_location', '').strip(),
            'delivery_location': request.form.get('delivery_location', '').strip(),
            'pickup_time': request.form.get('pickup_time', '').strip(),
            'delivery_time': request.form.get('delivery_time', '').strip(),
            'weight': request.form.get('weight', '').strip(),
            'commodity': request.form.get('commodity', '').strip(),
            'pricing': request.form.get('pricing', '0').strip(),
            'trip_miles': request.form.get('trip_miles', '0').strip(),
            'status': request.form.get('status', 'active').strip()
        }
        
        # Validate required fields
        if not load_data['pickup_location'] or not load_data['delivery_location']:
            flash('Pickup and delivery locations are required', 'error')
            return render_template('add_load.html', load_data=load_data)
        
        # Convert pricing and trip_miles to integers
        try:
            load_data['pricing'] = int(float(load_data['pricing']))
        except (ValueError, TypeError):
            load_data['pricing'] = 0
        
        try:
            load_data['trip_miles'] = int(float(load_data['trip_miles']))
        except (ValueError, TypeError):
            load_data['trip_miles'] = 0
        
        if ledger.add_load(load_data):
            flash('Load added successfully!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Error adding load', 'error')
            return render_template('add_load.html', load_data=load_data)
    
    return render_template('add_load.html')


@app.route('/parse_dat', methods=['POST'])
def parse_dat():
    """Parse pasted DAT posting format and return structured data."""
    dat_text = request.json.get('dat_text', '')
    
    if not dat_text:
        return jsonify({'error': 'No text provided'}), 400
    
    import re
    parsed = {
        'pickup_location': '',
        'delivery_location': '',
        'pickup_time': '',
        'delivery_time': '',
        'weight': '',
        'commodity': '',
        'pricing': '',
        'trip_miles': ''
    }
    
    lines = dat_text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        line_lower = line.lower()
        
        # Parse pickup location and time
        if any(keyword in line_lower for keyword in ['pickup', 'pick up']):
            if ':' in line:
                # Extract everything after the colon
                after_colon = line.split(':', 1)[1].strip()
                
                # Try to separate location from time
                # Pattern: "City, State by TIME" or "City, State TIME"
                location_match = re.search(r'^([^,]+(?:,\s*[A-Z]{2})?)\s*(?:by|at|before)?\s*(.*)$', after_colon, re.IGNORECASE)
                if location_match:
                    location = location_match.group(1).strip()
                    time_part = location_match.group(2).strip()
                    
                    if not parsed['pickup_location']:
                        parsed['pickup_location'] = location
                    
                    # Extract time keywords
                    if time_part and any(word in time_part.lower() for word in ['by', 'at', 'before', '1800', '0800', '17', '18', '19', '20']):
                        if not parsed['pickup_time']:
                            # Extract just the time portion
                            time_match = re.search(r'(?:by|at|before)?\s*(.+)$', time_part, re.IGNORECASE)
                            if time_match:
                                parsed['pickup_time'] = time_match.group(1).strip()
                            else:
                                parsed['pickup_time'] = time_part
                else:
                    # Fallback: try to extract just the location part
                    if not parsed['pickup_location']:
                        # Remove time keywords and everything after
                        location_only = re.sub(r'\s*(?:by|at|before).*$', '', after_colon, flags=re.IGNORECASE)
                        parsed['pickup_location'] = location_only.strip()
                        
                        # Extract time if present
                        time_match = re.search(r'(?:by|at|before)\s*(.+)$', after_colon, re.IGNORECASE)
                        if time_match:
                            parsed['pickup_time'] = time_match.group(1).strip()
        
        # Parse delivery location and time
        if any(keyword in line_lower for keyword in ['deliver', 'delivery', 'drop', 'dropoff', 'destination']):
            # Handle "Deliver to" or "Delivery:" patterns
            after_colon = ''
            if ':' in line:
                after_colon = line.split(':', 1)[1].strip()
            elif 'to' in line_lower:
                # Extract after "to"
                to_match = re.search(r'to\s+(.+)$', line, re.IGNORECASE)
                if to_match:
                    after_colon = to_match.group(1).strip()
                else:
                    after_colon = line
            else:
                after_colon = line
            
            # Try to separate location from time
            # Pattern: "City, State tomorrow at 0800 by appointment"
            location_match = re.search(r'^([^,]+(?:,\s*[A-Z]{2})?)\s*(.*)$', after_colon, re.IGNORECASE)
            if location_match:
                location = location_match.group(1).strip()
                time_part = location_match.group(2).strip()
                
                if not parsed['delivery_location']:
                    parsed['delivery_location'] = location
                
                # Extract time if present
                if time_part and any(word in time_part.lower() for word in ['tomorrow', 'by', 'at', 'appointment', '0800', '1800', '08', '18']):
                    if not parsed['delivery_time']:
                        parsed['delivery_time'] = time_part
            else:
                # Fallback
                if not parsed['delivery_location']:
                    # Try to extract just location (before time keywords)
                    location_only = re.sub(r'\s*(?:tomorrow|by|at|before|appointment).*$', '', after_colon, flags=re.IGNORECASE)
                    parsed['delivery_location'] = location_only.strip()
                    
                    # Extract time
                    time_match = re.search(r'(tomorrow|by|at|before|appointment).*$', after_colon, re.IGNORECASE)
                    if time_match:
                        parsed['delivery_time'] = time_match.group(0).strip()
        
        # Parse weight and commodity from same line
        if 'lbs' in line_lower or 'pounds' in line_lower:
            # Pattern: "35,000 lbs of Auto Parts" or "35,000 lbs Auto Parts"
            weight_match = re.search(r'([\d,]+)\s*(?:lbs|pounds)', line, re.IGNORECASE)
            if weight_match:
                weight_num = weight_match.group(1).replace(',', '')
                if not parsed['weight']:
                    parsed['weight'] = f"{int(weight_num):,} lbs"
            
            # Extract commodity (everything after "lbs of" or "lbs")
            commodity_match = re.search(r'(?:lbs|pounds)\s*(?:of\s+)?(.+)$', line, re.IGNORECASE)
            if commodity_match:
                commodity = commodity_match.group(1).strip()
                # Remove pricing if it's in the commodity line
                commodity = re.sub(r'\s*(?:paying|rate|price).*$', '', commodity, flags=re.IGNORECASE)
                if commodity and not parsed['commodity']:
                    parsed['commodity'] = commodity
        
        # Parse commodity separately if not found yet
        if any(keyword in line_lower for keyword in ['commodity', 'freight', 'cargo', 'goods']) and not parsed['commodity']:
            if ':' in line:
                commodity = line.split(':', 1)[1].strip()
                parsed['commodity'] = commodity
        
        # Parse miles
        if 'mi' in line_lower or 'miles' in line_lower:
            miles_match = re.search(r'(\d+)\s*(?:mi|miles)', line, re.IGNORECASE)
            if miles_match:
                parsed['trip_miles'] = miles_match.group(1)
        
        # Parse pricing (if included in DAT posting)
        if '$' in line or 'rate' in line_lower or 'paying' in line_lower:
            price_match = re.search(r'\$?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)', line)
            if price_match:
                price_str = price_match.group(1).replace(',', '')
                if not parsed['pricing']:
                    parsed['pricing'] = price_str
    
    # Fallback: Try parsing locations from "City, State to City, State" pattern
    if not parsed['pickup_location'] or not parsed['delivery_location']:
        subject_pattern = r'([^,\n]+(?:,\s*[A-Z]{2})?)\s+to\s+([^,\n]+(?:,\s*[A-Z]{2})?)'
        subject_match = re.search(subject_pattern, dat_text, re.IGNORECASE)
        if subject_match:
            if not parsed['pickup_location']:
                parsed['pickup_location'] = subject_match.group(1).strip()
            if not parsed['delivery_location']:
                parsed['delivery_location'] = subject_match.group(2).strip()
    
    return jsonify(parsed)


@app.route('/edit/<load_id>', methods=['GET', 'POST'])
def edit_load(load_id):
    """Edit an existing load."""
    # Load all loads (including inactive) to find the one we want
    all_loads = []
    if os.path.exists(ledger.csv_path):
        try:
            import csv
            with open(ledger.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                all_loads = list(reader)
        except Exception as e:
            logger.error(f"Error loading loads: {e}")
    
    load = next((l for l in all_loads if l.get('id') == load_id), None)
    
    if not load:
        flash('Load not found', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        load_data = {
            'pickup_location': request.form.get('pickup_location', '').strip(),
            'delivery_location': request.form.get('delivery_location', '').strip(),
            'pickup_time': request.form.get('pickup_time', '').strip(),
            'delivery_time': request.form.get('delivery_time', '').strip(),
            'weight': request.form.get('weight', '').strip(),
            'commodity': request.form.get('commodity', '').strip(),
            'pricing': request.form.get('pricing', '0').strip(),
            'trip_miles': request.form.get('trip_miles', '0').strip(),
            'status': request.form.get('status', 'active').strip()
        }
        
        # Convert pricing and trip_miles to integers
        try:
            load_data['pricing'] = int(float(load_data['pricing']))
        except (ValueError, TypeError):
            load_data['pricing'] = 0
        
        try:
            load_data['trip_miles'] = int(float(load_data['trip_miles']))
        except (ValueError, TypeError):
            load_data['trip_miles'] = 0
        
        if ledger.update_load(load_id, load_data):
            flash('Load updated successfully!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Error updating load', 'error')
    
    return render_template('edit_load.html', load=load)


@app.route('/delete/<load_id>', methods=['POST'])
def delete_load(load_id):
    """Delete or deactivate a load."""
    if ledger.update_load_status(load_id, 'inactive'):
        flash('Load deactivated', 'success')
    else:
        flash('Error deactivating load', 'error')
    return redirect(url_for('index'))


@app.route('/sync_dat', methods=['GET', 'POST'])
def sync_dat():
    """Sync loads from DAT API."""
    if not dat_api:
        flash('DAT API not configured. Please add DAT_API_KEY and DAT_API_SECRET to .env', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        try:
            results = dat_api.sync_loads(ledger)
            
            if results['success']:
                message = f"Sync complete: {results['added']} added, {results['updated']} updated"
                if results['errors']:
                    message += f" ({len(results['errors'])} errors)"
                flash(message, 'success' if not results['errors'] else 'info')
            else:
                flash(f"Sync failed: {', '.join(results['errors'])}", 'error')
            
            return redirect(url_for('index'))
        except Exception as e:
            logger.error(f"Error during DAT sync: {e}")
            flash(f"Error syncing from DAT: {e}", 'error')
            return redirect(url_for('index'))
    
    # GET request - show sync status
    return render_template('sync_dat.html', dat_configured=dat_api is not None)


@app.route('/api/dat_status', methods=['GET'])
def dat_status():
    """Get DAT API connection status."""
    if not dat_api:
        return jsonify({
            'configured': False,
            'authenticated': False,
            'message': 'DAT API not configured'
        })
    
    try:
        # Test connection
        test_loads = dat_api.get_posted_loads(limit=1)
        return jsonify({
            'configured': True,
            'authenticated': True,
            'connected': True,
            'test_loads': len(test_loads),
            'message': 'DAT API connected successfully'
        })
    except Exception as e:
        return jsonify({
            'configured': True,
            'authenticated': dat_api.access_token is not None,
            'connected': False,
            'error': str(e),
            'message': f'DAT API connection error: {e}'
        })


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5001)
