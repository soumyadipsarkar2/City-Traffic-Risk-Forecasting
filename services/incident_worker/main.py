"""
Incident worker that processes incident CSV data and emits incidents to Kafka.
"""
import csv
import os
import sys
import time
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from loguru import logger
import sys
sys.path.append('/app')

from libs.kafka_utils import get_producer, safe_send
from libs.schemas import Incident
from sqlalchemy import create_engine, text


class IncidentWorker:
    """Worker for processing incident data."""
    
    def __init__(self):
        self.producer = get_producer()
        self.db_engine = self.get_db_connection()
        self.incidents = self.load_incidents()
        self.current_index = 0
        
        logger.info(f"Incident worker initialized with {len(self.incidents)} incidents")
    
    def get_db_connection(self):
        """Create database connection."""
        db_url = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
        return create_engine(db_url)
    
    def load_incidents(self) -> List[Dict[str, Any]]:
        """Load incidents from CSV file."""
        incidents = []
        csv_path = '/app/data/incidents/incidents.csv'
        
        try:
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Parse timestamp
                    try:
                        ts = datetime.strptime(row['timestamp'], '%Y-%m-%d %H:%M:%S')
                    except ValueError:
                        # If parsing fails, use current time
                        ts = datetime.now()
                    
                    incident = {
                        'ts': ts,
                        'lat': float(row['lat']),
                        'lon': float(row['lon']),
                        'type': row['type'],
                        'severity': row['severity'],
                        'text': row.get('description', ''),
                        'source': 'csv'
                    }
                    incidents.append(incident)
            
            logger.info(f"Loaded {len(incidents)} incidents from CSV")
            return incidents
            
        except Exception as e:
            logger.error(f"Failed to load incidents: {e}")
            return []
    
    def create_incident(self, incident_data: Dict[str, Any]) -> Incident:
        """Create Incident object from data."""
        return Incident(
            ts=incident_data['ts'],
            city='nyc',  # Default city
            lat=incident_data['lat'],
            lon=incident_data['lon'],
            type=incident_data['type'],
            severity=incident_data['severity'],
            source=incident_data['source'],
            text=incident_data.get('text', '')
        )
    
    def store_incident(self, incident: Incident):
        """Store incident in database."""
        try:
            with self.db_engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO incidents (ts, city, lat, lon, type, severity, source, text)
                    VALUES (:ts, :city, :lat, :lon, :type, :severity, :source, :text)
                """), incident.dict())
                
                conn.commit()
                logger.debug(f"Stored incident: {incident.type} at {incident.lat}, {incident.lon}")
                
        except Exception as e:
            logger.error(f"Failed to store incident: {e}")
    
    def emit_incident(self, incident_data: Dict[str, Any]):
        """Emit incident to Kafka and store in database."""
        try:
            # Create incident object
            incident = self.create_incident(incident_data)
            
            # Store in database
            self.store_incident(incident)
            
            # Send to Kafka
            success = safe_send(
                self.producer,
                'incidents_raw',
                incident.dict(),
                key=f"{incident.lat}_{incident.lon}"
            )
            
            if success:
                logger.info(f"Emitted incident: {incident.type} ({incident.severity}) at {incident.lat}, {incident.lon}")
            else:
                logger.error(f"Failed to emit incident: {incident.type}")
                
        except Exception as e:
            logger.error(f"Error emitting incident: {e}")
    
    def get_next_incident(self) -> Dict[str, Any]:
        """Get next incident from the list (cycling through)."""
        if not self.incidents:
            return None
        
        incident = self.incidents[self.current_index].copy()
        
        # Update timestamp to current time
        incident['ts'] = datetime.now()
        
        # Move to next incident
        self.current_index = (self.current_index + 1) % len(self.incidents)
        
        return incident
    
    def run(self):
        """Main worker loop."""
        logger.info("Starting incident worker")
        
        # Emit incidents every 30-60 seconds
        while True:
            try:
                # Get next incident
                incident_data = self.get_next_incident()
                
                if incident_data:
                    self.emit_incident(incident_data)
                
                # Wait 30-60 seconds before next incident
                wait_time = random.randint(30, 60)
                logger.debug(f"Waiting {wait_time} seconds before next incident")
                time.sleep(wait_time)
                
            except KeyboardInterrupt:
                logger.info("Incident worker stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in incident worker: {e}")
                time.sleep(10)  # Wait before retrying


def main():
    """Main entry point."""
    logger.info("Starting incident worker service")
    
    try:
        worker = IncidentWorker()
        worker.run()
    except KeyboardInterrupt:
        logger.info("Incident worker stopped by user")
    except Exception as e:
        logger.error(f"Incident worker failed: {e}")
        raise


if __name__ == "__main__":
    main()
