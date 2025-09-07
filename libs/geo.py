"""
Geographic utilities for distance calculations and spatial operations.
"""
import math
from typing import Tuple, List, Dict, Any


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on Earth.
    
    Args:
        lat1, lon1: Latitude and longitude of first point in decimal degrees
        lat2, lon2: Latitude and longitude of second point in decimal degrees
    
    Returns:
        Distance in kilometers
    """
    # Convert decimal degrees to radians
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    # Radius of earth in kilometers
    r = 6371
    return c * r


def create_bbox(center_lat: float, center_lon: float, radius_km: float) -> Tuple[float, float, float, float]:
    """
    Create a bounding box around a center point.
    
    Args:
        center_lat: Center latitude
        center_lon: Center longitude
        radius_km: Radius in kilometers
    
    Returns:
        Tuple of (min_lat, min_lon, max_lat, max_lon)
    """
    # Approximate conversion: 1 degree ≈ 111 km
    lat_delta = radius_km / 111.0
    lon_delta = radius_km / (111.0 * math.cos(math.radians(center_lat)))
    
    return (
        center_lat - lat_delta,  # min_lat
        center_lon - lon_delta,  # min_lon
        center_lat + lat_delta,  # max_lat
        center_lon + lon_delta   # max_lon
    )


def find_points_within_radius(
    center_lat: float, 
    center_lon: float, 
    points: List[Dict[str, Any]], 
    radius_km: float
) -> List[Dict[str, Any]]:
    """
    Find all points within a given radius of a center point.
    
    Args:
        center_lat: Center latitude
        center_lon: Center longitude
        points: List of point dictionaries with 'lat' and 'lon' keys
        radius_km: Search radius in kilometers
    
    Returns:
        List of points within the radius
    """
    within_radius = []
    
    for point in points:
        distance = haversine_distance(
            center_lat, center_lon,
            point['lat'], point['lon']
        )
        
        if distance <= radius_km:
            point_with_distance = point.copy()
            point_with_distance['distance_km'] = distance
            within_radius.append(point_with_distance)
    
    return within_radius


def calculate_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the bearing between two points.
    
    Args:
        lat1, lon1: First point coordinates
        lat2, lon2: Second point coordinates
    
    Returns:
        Bearing in degrees (0-360)
    """
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    
    dlon = lon2 - lon1
    
    y = math.sin(dlon) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    
    bearing = math.atan2(y, x)
    bearing = math.degrees(bearing)
    bearing = (bearing + 360) % 360
    
    return bearing


def is_point_in_polygon(point_lat: float, point_lon: float, polygon: List[Tuple[float, float]]) -> bool:
    """
    Check if a point is inside a polygon using ray casting algorithm.
    
    Args:
        point_lat: Point latitude
        point_lon: Point longitude
        polygon: List of (lat, lon) tuples defining the polygon
    
    Returns:
        True if point is inside polygon
    """
    x, y = point_lon, point_lat
    n = len(polygon)
    inside = False
    
    p1x, p1y = polygon[0]
    for i in range(1, n + 1):
        p2x, p2y = polygon[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y
    
    return inside


def get_city_bounds(city: str) -> Tuple[float, float, float, float]:
    """
    Get approximate bounding box for major cities.
    
    Args:
        city: City name (lowercase)
    
    Returns:
        Tuple of (min_lat, min_lon, max_lat, max_lon)
    """
    city_bounds = {
        'nyc': (40.4774, -74.2591, 40.9176, -73.7004),
        'chicago': (41.6445, -87.9401, 42.0230, -87.5240),
        'seattle': (47.4812, -122.4597, 47.7341, -122.2244),
        'austin': (30.0987, -97.9384, 30.5169, -97.5616),
        'sf': (37.7049, -122.5158, 37.8324, -122.3482),
    }
    
    return city_bounds.get(city.lower(), (0, 0, 0, 0))
