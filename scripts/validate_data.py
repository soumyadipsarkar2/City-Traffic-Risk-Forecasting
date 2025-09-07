#!/usr/bin/env python3
"""
Complete validation script for all data sources
"""

import requests
import psycopg2
from kafka import KafkaProducer, KafkaConsumer
import json
import os
from dotenv import load_dotenv

load_dotenv()

def main():
    """Run all validation tests"""
    print("🔍 Validating City Traffic Safety MVP Data Sources")
    print("=" * 50)
    
    # Test cameras
    print("\n📷 Testing NYC Traffic Cameras...")
    test_cameras()
    
    # Test weather
    print("\n🌤️  Testing Weather APIs...")
    test_weather()
    
    # Test incidents
    print("\n🚨 Testing Incident Data...")
    test_incidents()
    
    # Test database
    print("\n🗄️  Testing Database...")
    test_database()
    
    # Test Kafka
    print("\n📡 Testing Kafka...")
    test_kafka()
    
    print("\n✅ Validation complete!")

def test_cameras():
    """Test camera accessibility"""
    cameras = [
        "http://207.251.86.238/cctv200.jpg",
        "http://207.251.86.238/cctv19.jpg",
        "http://207.251.86.238/cctv447.jpg"
    ]
    
    for url in cameras:
        try:
            response = requests.head(url, timeout=5)
            if response.status_code == 200:
                print(f"  ✓ {url}")
            else:
                print(f"  ✗ {url} - Status: {response.status_code}")
        except Exception as e:
            print(f"  ✗ {url} - Error: {e}")

def test_weather():
    """Test weather API"""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        'latitude': 40.7549,
        'longitude': -73.9840,
        'current': 'temperature_2m,precipitation,wind_speed_10m,visibility',
        'timezone': 'auto'
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if 'current' in data:
            print(f"  ✓ Open-Meteo API - Temp: {data['current']['temperature_2m']}°C")
        else:
            print("  ✗ Open-Meteo API - Invalid response")
    except Exception as e:
        print(f"  ✗ Open-Meteo API - Error: {e}")

def test_incidents():
    """Test incident data"""
    url = "https://data.cityofnewyork.us/resource/h9gi-nx95.json"
    params = {'$limit': 1, '$order': 'crash_date DESC'}
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        if len(data) > 0:
            print(f"  ✓ NYC Incident Data - Latest: {data[0].get('crash_date', 'N/A')}")
        else:
            print("  ✗ NYC Incident Data - No data")
    except Exception as e:
        print(f"  ✗ NYC Incident Data - Error: {e}")

def test_database():
    """Test database connection"""
    try:
        conn_string = f"postgresql://{os.getenv('POSTGRES_USER','traf')}:{os.getenv('POSTGRES_PASSWORD','change-me')}@{os.getenv('POSTGRES_HOST','timescaledb')}:{os.getenv('POSTGRES_PORT','5432')}/{os.getenv('POSTGRES_DB','traf')}"
        conn = psycopg2.connect(conn_string)
        cur = conn.cursor()
        cur.execute("SELECT version()")
        version = cur.fetchone()[0]
        print(f"  ✓ Database - {version}")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"  ✗ Database - Error: {e}")

def test_kafka():
    """Test Kafka connection"""
    try:
        brokers = os.getenv('KAFKA_BROKERS', 'kafka:9092').split(',')
        producer = KafkaProducer(bootstrap_servers=brokers)
        print("  ✓ Kafka - Connection successful")
        producer.close()
    except Exception as e:
        print(f"  ✗ Kafka - Error: {e}")

if __name__ == "__main__":
    main()
