"""CSV ledger management for load details."""
import csv
import os
from typing import List, Dict, Optional
from rapidfuzz import fuzz, process
import logging

logger = logging.getLogger(__name__)


class LoadLedger:
    """Manages load data stored in CSV format."""
    
    REQUIRED_COLUMNS = [
        'id', 'pickup_location', 'delivery_location', 'pickup_time',
        'delivery_time', 'weight', 'commodity', 'pricing', 'trip_miles', 'status'
    ]
    
    def __init__(self, csv_path: str):
        """Initialize ledger with CSV file path."""
        self.csv_path = csv_path
        self._ensure_csv_exists()
    
    def _ensure_csv_exists(self):
        """Create CSV file with headers if it doesn't exist."""
        if not os.path.exists(self.csv_path):
            # Create directory if it doesn't exist (for OneDrive paths)
            csv_dir = os.path.dirname(self.csv_path)
            if csv_dir and not os.path.exists(csv_dir):
                os.makedirs(csv_dir, exist_ok=True)
                logger.info(f"Created directory: {csv_dir}")
            
            logger.info(f"Creating new CSV file: {self.csv_path}")
            with open(self.csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=self.REQUIRED_COLUMNS)
                writer.writeheader()
    
    def load_all(self) -> List[Dict]:
        """Load all active loads from CSV."""
        loads = []
        if not os.path.exists(self.csv_path):
            return loads
        
        try:
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Only return active loads
                    if row.get('status', '').lower() == 'active':
                        # Convert pricing to int
                        if 'pricing' in row and row['pricing']:
                            try:
                                row['pricing'] = int(float(row['pricing']))
                            except (ValueError, TypeError):
                                row['pricing'] = 0
                        loads.append(row)
        except Exception as e:
            logger.error(f"Error loading loads from CSV: {e}")
        
        return loads
    
    def add_load(self, load_data: Dict) -> bool:
        """Add a new load to the CSV."""
        try:
            # Ensure all required columns are present
            for col in self.REQUIRED_COLUMNS:
                if col not in load_data:
                    load_data[col] = ''
            
            # Set default status if not provided
            if not load_data.get('status'):
                load_data['status'] = 'active'
            
            # Append to CSV
            file_exists = os.path.exists(self.csv_path)
            with open(self.csv_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=self.REQUIRED_COLUMNS)
                if not file_exists:
                    writer.writeheader()
                writer.writerow(load_data)
            
            logger.info(f"Added load: {load_data.get('id', 'unknown')}")
            return True
        except Exception as e:
            logger.error(f"Error adding load: {e}")
            return False
    
    def find_match(self, pickup: str, delivery: str) -> Optional[Dict]:
        """
        Find a matching load based on pickup and delivery locations.
        Uses fuzzy matching to handle variations.
        """
        loads = self.load_all()
        if not loads:
            return None
        
        # Normalize locations for comparison
        pickup_normalized = self._normalize_location(pickup)
        delivery_normalized = self._normalize_location(delivery)
        
        best_match = None
        best_score = 0
        
        for load in loads:
            load_pickup = self._normalize_location(load.get('pickup_location', ''))
            load_delivery = self._normalize_location(load.get('delivery_location', ''))
            
            # Calculate match scores
            pickup_score = fuzz.ratio(pickup_normalized, load_pickup)
            delivery_score = fuzz.ratio(delivery_normalized, load_delivery)
            
            # Combined score (both locations must match reasonably well)
            combined_score = (pickup_score + delivery_score) / 2
            
            # Require at least 70% match on both locations
            if pickup_score >= 70 and delivery_score >= 70 and combined_score > best_score:
                best_score = combined_score
                best_match = load
        
        if best_match:
            logger.info(f"Matched load {best_match.get('id')} with score {best_score:.1f}%")
        
        return best_match
    
    def _normalize_location(self, location: str) -> str:
        """Normalize location string for comparison."""
        if not location:
            return ''
        # Convert to lowercase, remove extra spaces, remove commas
        normalized = location.lower().strip().replace(',', '').replace('.', '')
        # Remove common abbreviations variations
        normalized = normalized.replace(' oh ', ' ohio ').replace(' in ', ' indiana ')
        return normalized
    
    def update_load(self, load_id: str, load_data: Dict) -> bool:
        """Update an existing load with new data."""
        if not os.path.exists(self.csv_path):
            return False
        
        try:
            # Read all rows
            rows = []
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            # Update matching row
            updated = False
            for row in rows:
                if row.get('id') == load_id:
                    # Update all fields
                    for key, value in load_data.items():
                        if key in self.REQUIRED_COLUMNS:
                            row[key] = str(value) if value is not None else ''
                    updated = True
                    break
            
            if updated:
                # Write back to CSV
                with open(self.csv_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=self.REQUIRED_COLUMNS)
                    writer.writeheader()
                    writer.writerows(rows)
                logger.info(f"Updated load {load_id}")
                return True
            else:
                logger.warning(f"Load {load_id} not found for update")
                return False
        except Exception as e:
            logger.error(f"Error updating load: {e}")
            return False
    
    def update_load_status(self, load_id: str, status: str) -> bool:
        """Update the status of a load."""
        return self.update_load(load_id, {'status': status})