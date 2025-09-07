"""
Tests for geographic utilities.
"""
import pytest
from libs.geo import haversine_distance, create_bbox, find_points_within_radius, get_city_bounds


def test_haversine_distance():
    """Test haversine distance calculation."""
    # Distance between NYC and Chicago (approximately 790 miles = 1271 km)
    nyc_lat, nyc_lon = 40.7589, -73.9851
    chicago_lat, chicago_lon = 41.8781, -87.6298
    
    distance = haversine_distance(nyc_lat, nyc_lon, chicago_lat, chicago_lon)
    
    # Should be approximately 1271 km (allow 10% tolerance)
    assert 1100 <= distance <= 1400
    
    # Distance to self should be 0
    assert haversine_distance(nyc_lat, nyc_lon, nyc_lat, nyc_lon) == 0


def test_create_bbox():
    """Test bounding box creation."""
    center_lat, center_lon = 40.7589, -73.9851
    radius_km = 1.0
    
    min_lat, min_lon, max_lat, max_lon = create_bbox(center_lat, center_lon, radius_km)
    
    assert min_lat < center_lat < max_lat
    assert min_lon < center_lon < max_lon
    
    # Check that the bbox is roughly square
    lat_range = max_lat - min_lat
    lon_range = max_lon - min_lon
    assert abs(lat_range - lon_range) < 0.01  # Should be roughly equal


def test_find_points_within_radius():
    """Test finding points within radius."""
    center_lat, center_lon = 40.7589, -73.9851
    radius_km = 1.0
    
    points = [
        {'lat': 40.7589, 'lon': -73.9851, 'id': 'center'},  # Same point
        {'lat': 40.7600, 'lon': -73.9851, 'id': 'nearby'},  # Close
        {'lat': 40.8000, 'lon': -73.9851, 'id': 'far'},     # Far
    ]
    
    within_radius = find_points_within_radius(center_lat, center_lon, points, radius_km)
    
    # Should find at least the center point
    assert len(within_radius) >= 1
    
    # Check that distance is included
    for point in within_radius:
        assert 'distance_km' in point
        assert point['distance_km'] <= radius_km


def test_get_city_bounds():
    """Test city bounds retrieval."""
    # Test known cities
    nyc_bounds = get_city_bounds('nyc')
    assert len(nyc_bounds) == 4
    assert nyc_bounds[0] < nyc_bounds[2]  # min_lat < max_lat
    assert nyc_bounds[1] < nyc_bounds[3]  # min_lon < max_lon
    
    # Test unknown city
    unknown_bounds = get_city_bounds('unknown_city')
    assert unknown_bounds == (0, 0, 0, 0)
