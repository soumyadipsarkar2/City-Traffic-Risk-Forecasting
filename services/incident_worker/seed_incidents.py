"""
Script to seed incident data into the database.
"""
import csv
import os
import sys
from datetime import datetime
import sys
sys.path.append('/app')

from sqlalchemy import create_engine, text


def get_db_connection():
    """Create database connection."""
    db_url = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
    return create_engine(db_url)


def seed_incidents():
    """Load incidents from CSV and insert into database."""
    try:
        # Load incident data
        csv_path = '/app/data/incidents/incidents.csv'
        incidents = []
        
        with open(csv_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Parse timestamp
                try:
                    ts = datetime.strptime(row['timestamp'], '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    ts = datetime.now()
                
                incidents.append({
                    'ts': ts,
                    'city': 'nyc',
                    'lat': float(row['lat']),
                    'lon': float(row['lon']),
                    'type': row['type'],
                    'severity': row['severity'],
                    'source': 'csv',
                    'text': row.get('description', '')
                })
        
        # Connect to database
        engine = get_db_connection()
        
        # Insert incidents
        with engine.connect() as conn:
            for incident in incidents:
                conn.execute(text("""
                    INSERT INTO incidents (ts, city, lat, lon, type, severity, source, text)
                    VALUES (:ts, :city, :lat, :lon, :type, :severity, :source, :text)
                """), incident)
            
            conn.commit()
        
        print(f"Successfully seeded {len(incidents)} incidents")
        
    except Exception as e:
        print(f"Error seeding incidents: {e}")
        raise


if __name__ == "__main__":
    seed_incidents()
