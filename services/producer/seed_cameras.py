"""
Script to seed camera metadata into the database.
"""
import json
import os
import sys
sys.path.append('/app')

from sqlalchemy import create_engine, text
from libs.schemas import CameraMeta


def get_db_connection():
    """Create database connection."""
    db_url = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
    return create_engine(db_url)


def seed_cameras():
    """Load cameras from JSON and insert into database."""
    try:
        # Load camera data
        with open('/app/data/seed/cameras.json', 'r') as f:
            cameras_data = json.load(f)
        
        # Connect to database
        engine = get_db_connection()
        
        # Insert cameras
        with engine.connect() as conn:
            for camera_data in cameras_data:
                camera = CameraMeta(**camera_data)
                
                # Upsert camera metadata
                conn.execute(text("""
                    INSERT INTO camera_meta (camera_id, city, lat, lon, label)
                    VALUES (:camera_id, :city, :lat, :lon, :label)
                    ON CONFLICT (camera_id) DO UPDATE SET
                        city = EXCLUDED.city,
                        lat = EXCLUDED.lat,
                        lon = EXCLUDED.lon,
                        label = EXCLUDED.label
                """), {
                    'camera_id': camera.camera_id,
                    'city': camera.city,
                    'lat': camera.lat,
                    'lon': camera.lon,
                    'label': camera.label
                })
            
            conn.commit()
        
        print(f"Successfully seeded {len(cameras_data)} cameras")
        
    except Exception as e:
        print(f"Error seeding cameras: {e}")
        raise


if __name__ == "__main__":
    seed_cameras()
