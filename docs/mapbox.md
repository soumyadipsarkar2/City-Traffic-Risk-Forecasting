# Mapbox Integration

## Overview

Mapbox provides mapping and geospatial services for the Streamlit UI. It offers high-quality maps, geocoding, and routing capabilities.

## Getting Started

### 1. Create Mapbox Account

1. Visit: https://account.mapbox.com/
2. Sign up for a free account
3. Verify your email address

### 2. Get Access Token

1. Go to: https://account.mapbox.com/access-tokens/
2. Click "Create a token"
3. Name your token (e.g., "city-traffic-safety-mvp")
4. Copy the generated token

### 3. Configure Environment

Add your token to the `.env` file:

```bash
MAPBOX_TOKEN=pk.eyJ1IjoieW91cnVzZXJuYW1lIiwiYSI6ImNsZXhhbXBsZTAwMDAwMHBqZXhhbXBsZSJ9.example_token_here
```

## Mapbox GL JS Integration

### Basic Setup

```html
<!DOCTYPE html>
<html>
<head>
    <script src='https://api.mapbox.com/mapbox-gl-js/v2.15.0/mapbox-gl.js'></script>
    <link href='https://api.mapbox.com/mapbox-gl-js/v2.15.0/mapbox-gl.css' rel='stylesheet' />
</head>
<body>
    <div id='map' style='width: 100%; height: 400px;'></div>
    <script>
        mapboxgl.accessToken = 'YOUR_MAPBOX_TOKEN';
        const map = new mapboxgl.Map({
            container: 'map',
            style: 'mapbox://styles/mapbox/streets-v12',
            center: [-73.9851, 40.7589], // NYC coordinates
            zoom: 12
        });
    </script>
</body>
</html>
```

### Streamlit Integration

```python
import streamlit as st
import requests

# Set Mapbox token
MAPBOX_TOKEN = st.secrets["MAPBOX_TOKEN"]

# Create map
st.mapbox(
    data=df,
    lat="lat",
    lon="lon",
    color="risk",
    size="volume",
    zoom=12,
    map_style="mapbox://styles/mapbox/streets-v12"
)
```

## Map Styles

### Available Styles

| Style | Description | Use Case |
|-------|-------------|----------|
| `mapbox://styles/mapbox/streets-v12` | Standard street map | General navigation |
| `mapbox://styles/mapbox/outdoors-v12` | Outdoor recreation | Traffic monitoring |
| `mapbox://styles/mapbox/light-v11` | Light theme | Data visualization |
| `mapbox://styles/mapbox/dark-v11` | Dark theme | Night mode |
| `mapbox://styles/mapbox/satellite-v9` | Satellite imagery | Aerial view |
| `mapbox://styles/mapbox/satellite-streets-v12` | Satellite + streets | Hybrid view |

### Custom Styles

Create custom styles at: https://studio.mapbox.com/

## Static Images API

### Generate Map Images

```python
import requests

def get_map_image(lat, lon, zoom=12, width=400, height=300):
    """Generate a static map image"""
    url = f"https://api.mapbox.com/styles/v1/mapbox/streets-v12/static/{lon},{lat},{zoom}/{width}x{height}@2x"
    params = {
        'access_token': MAPBOX_TOKEN,
        'attribution': 'false',
        'logo': 'false'
    }
    
    response = requests.get(url, params=params)
    return response.content

# Usage
image_data = get_map_image(40.7589, -73.9851, zoom=15)
with open('map.png', 'wb') as f:
    f.write(image_data)
```

### Add Markers to Static Images

```python
def get_map_with_markers(lat, lon, markers, zoom=12, width=400, height=300):
    """Generate static map with custom markers"""
    # Create marker string
    marker_str = "|".join([f"pin-s+ff0000({lon},{lat})" for lat, lon in markers])
    
    url = f"https://api.mapbox.com/styles/v1/mapbox/streets-v12/static/{marker_str}/{lon},{lat},{zoom}/{width}x{height}@2x"
    params = {
        'access_token': MAPBOX_TOKEN,
        'attribution': 'false',
        'logo': 'false'
    }
    
    response = requests.get(url, params=params)
    return response.content
```

## Geocoding API

### Forward Geocoding

```python
def geocode_address(address):
    """Convert address to coordinates"""
    url = "https://api.mapbox.com/geocoding/v5/mapbox.places/{}.json".format(address)
    params = {
        'access_token': MAPBOX_TOKEN,
        'limit': 1
    }
    
    response = requests.get(url, params=params)
    data = response.json()
    
    if data['features']:
        feature = data['features'][0]
        return {
            'lat': feature['center'][1],
            'lon': feature['center'][0],
            'place_name': feature['place_name']
        }
    return None

# Usage
result = geocode_address("Times Square, New York")
if result:
    print(f"Coordinates: {result['lat']}, {result['lon']}")
```

### Reverse Geocoding

```python
def reverse_geocode(lat, lon):
    """Convert coordinates to address"""
    url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{lon},{lat}.json"
    params = {
        'access_token': MAPBOX_TOKEN,
        'limit': 1
    }
    
    response = requests.get(url, params=params)
    data = response.json()
    
    if data['features']:
        feature = data['features'][0]
        return feature['place_name']
    return None

# Usage
address = reverse_geocode(40.7589, -73.9851)
print(f"Address: {address}")
```

## Traffic Data Integration

### Real-time Traffic

```python
def get_traffic_data(bbox):
    """Get real-time traffic data for bounding box"""
    url = "https://api.mapbox.com/traffic/v1/traffic"
    params = {
        'access_token': MAPBOX_TOKEN,
        'bbox': bbox,  # "minLon,minLat,maxLon,maxLat"
        'zoom': 12
    }
    
    response = requests.get(url, params=params)
    return response.json()
```

### Traffic Incidents

```python
def get_traffic_incidents(bbox):
    """Get traffic incidents for bounding box"""
    url = "https://api.mapbox.com/traffic/v1/incidents"
    params = {
        'access_token': MAPBOX_TOKEN,
        'bbox': bbox
    }
    
    response = requests.get(url, params=params)
    return response.json()
```

## Rate Limits

### Free Tier Limits

- **Map loads**: 50,000 per month
- **Geocoding**: 100,000 requests per month
- **Static images**: 50,000 per month
- **Traffic data**: 10,000 requests per month

### Monitoring Usage

Check your usage at: https://account.mapbox.com/usage/

### Upgrading

- **Pay-as-you-go**: $0.50 per 1,000 additional requests
- **Annual plans**: Volume discounts available
- **Enterprise**: Custom pricing for high-volume usage

## Security Best Practices

### Token Security

1. **Never commit tokens to version control**
2. **Use environment variables**
3. **Rotate tokens regularly**
4. **Use URL restrictions for production**

### URL Restrictions

```bash
# Restrict token to specific domains
https://yourdomain.com/*
https://localhost:8501/*
```

### Token Scopes

- **Public**: For client-side applications
- **Secret**: For server-side applications
- **Uploads**: For uploading custom data

## Troubleshooting

### Common Issues

1. **Invalid token error**:
   ```bash
   # Check token format
   echo $MAPBOX_TOKEN | grep -E "^pk\."
   ```

2. **Rate limit exceeded**:
   ```bash
   # Check usage
   curl "https://api.mapbox.com/geocoding/v5/mapbox.places/New%20York.json?access_token=$MAPBOX_TOKEN"
   ```

3. **CORS issues**:
   ```javascript
   // Add CORS headers
   mapboxgl.accessToken = 'YOUR_TOKEN';
   ```

### Debug Mode

```python
# Enable debug mode for development
import os
os.environ['MAPBOX_DEBUG'] = 'true'
```

## Production Considerations

### Performance

- **Use CDN**: Mapbox serves content from global CDN
- **Cache tiles**: Implement client-side tile caching
- **Optimize requests**: Batch geocoding requests when possible

### Monitoring

- **Usage tracking**: Monitor API usage and costs
- **Error handling**: Implement proper error handling for API failures
- **Fallback maps**: Provide fallback options if Mapbox is unavailable

### Cost Optimization

- **Efficient queries**: Use bounding boxes instead of large areas
- **Caching**: Cache geocoding results
- **Batch processing**: Group multiple requests together
