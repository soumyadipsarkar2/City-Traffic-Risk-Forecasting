#!/usr/bin/env python3
"""
Geocode camera locations using Nominatim/OpenStreetMap
"""

import os
import time
import requests
import psycopg2
from dotenv import load_dotenv

load_dotenv()

# Database connection
PG_DSN = f"dbname={os.getenv('POSTGRES_DB','traf')} user={os.getenv('POSTGRES_USER','traf')} password={os.getenv('POSTGRES_PASSWORD','change-me')} host={os.getenv('POSTGRES_HOST','timescaledb')} port={os.getenv('POSTGRES_PORT','5432')}"

def geocode_address(address):
    """Geocode address using Nominatim"""
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        'q': f"{address}, New York, NY",
        'format': 'json',
        'limit': 1,
        'countrycodes': 'us'
    }
    
    headers = {
        'User-Agent': 'CityTrafficSafetyMVP/1.0'
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        if data:
            return {
                'lat': float(data[0]['lat']),
                'lon': float(data[0]['lon']),
                'display_name': data[0]['display_name']
            }
        return None
        
    except Exception as e:
        print(f"Geocoding error for '{address}': {e}")
        return None

def update_camera_coordinates():
    """Update camera coordinates for cameras without lat/lon"""
    with psycopg2.connect(PG_DSN) as conn, conn.cursor() as cur:
        # Get cameras without coordinates
        cur.execute("""
            SELECT camera_id, label 
            FROM camera_meta 
            WHERE lat IS NULL OR lon IS NULL
        """)
        
        cameras = cur.fetchall()
        print(f"Found {len(cameras)} cameras without coordinates")
        
        for camera_id, label in cameras:
            if not label:
                print(f"Skipping {camera_id} - no label")
                continue
                
            print(f"Geocoding {camera_id}: {label}")
            
            # Geocode the address
            result = geocode_address(label)
            
            if result:
                # Update database
                cur.execute("""
                    UPDATE camera_meta 
                    SET lat = %s, lon = %s 
                    WHERE camera_id = %s
                """, (result['lat'], result['lon'], camera_id))
                
                print(f"  ✓ Updated: {result['lat']}, {result['lon']}")
                print(f"  Location: {result['display_name']}")
            else:
                print(f"  ✗ Failed to geocode")
            
            # Rate limiting - Nominatim allows 1 request per second
            time.sleep(1.1)
        
        conn.commit()
        print("Geocoding complete!")

def main():
    """Main function"""
    print("🗺️  Geocoding camera locations...")
    update_camera_coordinates()

if __name__ == "__main__":
    main()
