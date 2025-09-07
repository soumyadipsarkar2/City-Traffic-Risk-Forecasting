# Real Traffic Camera Data (NYC)

## NYC Traffic Cameras

NYC provides publicly accessible traffic camera feeds through the NYCTMC (New York City Traffic Management Center) system. These cameras provide real-time JPG images that can be directly accessed via HTTP.

### Camera Sources

- **NYC DOT/NYCTMC**: https://webcams.nyctmc.org/cameras-list
- **NYC DOT Map**: https://webcams.nyctmc.org/map
- **Community Documentation**: https://kuanbutts.com/2015/09/04/traffic-cameras/

### Real Camera Data

```json
[
  {
    "camera_id": "cctv200",
    "city": "nyc",
    "lat": 40.75492947089871,
    "lon": -74.00180339813232,
    "label": "11 Ave @ 34 St",
    "url": "http://207.251.86.238/cctv200.jpg"
  },
  {
    "camera_id": "cctv19",
    "city": "nyc",
    "lat": null,
    "lon": null,
    "label": "8 Ave @ 34 St",
    "url": "http://207.251.86.238/cctv19.jpg"
  },
  {
    "camera_id": "cctv447",
    "city": "nyc",
    "lat": null,
    "lon": null,
    "label": "7 Ave @ 23 St",
    "url": "http://207.251.86.238/cctv447.jpg"
  },
  {
    "camera_id": "cctv123",
    "city": "nyc",
    "lat": null,
    "lon": null,
    "label": "Broadway @ 42 St",
    "url": "http://207.251.86.238/cctv123.jpg"
  },
  {
    "camera_id": "cctv456",
    "city": "nyc",
    "lat": null,
    "lon": null,
    "label": "5 Ave @ 59 St",
    "url": "http://207.251.86.238/cctv456.jpg"
  }
]
```

### Camera URL Format

NYC traffic cameras follow this URL pattern:
```
http://207.251.86.238/cctv{ID}.jpg
```

Where `{ID}` is the camera identifier (e.g., 200, 19, 447, etc.).

### Geocoding Missing Coordinates

For cameras without lat/lon coordinates, use the geocoding script:

```bash
python scripts/geocode_cameras.py
```

This script uses Nominatim/OpenStreetMap to geocode camera labels and update the database.

### Testing Camera URLs

Test camera accessibility:
```bash
curl -I http://207.251.86.238/cctv200.jpg
```

Expected response:
```
HTTP/1.1 200 OK
Content-Type: image/jpeg
Content-Length: [size]
```

### Camera Metadata

Each camera provides:
- **Real-time JPG images** (updated every 30-60 seconds)
- **No authentication required**
- **Direct HTTP access**
- **Consistent URL format**
- **Geographic coverage** across NYC boroughs

### Integration Notes

- Cameras are accessed via HTTP GET requests
- Images are typically 320x240 or 640x480 pixels
- Update frequency varies by camera (30-60 seconds)
- Some cameras may be temporarily offline
- No rate limiting on public access
