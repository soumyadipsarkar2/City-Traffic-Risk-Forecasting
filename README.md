# City Traffic Safety MVP

A production-style MVP for real-time traffic monitoring and safety prediction using computer vision, machine learning, and streaming data processing.

## 🎯 Overview

This system provides:
- **Real-time traffic monitoring** from public camera feeds
- **Vehicle detection** using YOLOv8 computer vision
- **Traffic volume prediction** with LightGBM machine learning
- **Incident tracking** and risk assessment
- **Interactive web dashboard** with live updates

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Camera Feeds  │    │   Incident CSV  │    │  Weather API    │
│   (Public URLs) │    │   (Historical)  │    │  (Open-Meteo)   │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          ▼                      ▼                      ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Producer      │    │ Incident Worker │    │ Weather Worker  │
│   (Image Fetch) │    │   (CSV Stream)  │    │  (API Polling)  │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          ▼                      ▼                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Kafka Topics                            │
│  camera_frames │ cv_detections │ counts_1min │ incidents_raw   │
└─────────────────────────────────────────────────────────────────┘
          │                      │                      │
          ▼                      ▼                      ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   CV Worker     │    │   Aggregator    │    │   TimescaleDB   │
│   (YOLOv8)      │    │ (1-min Windows) │    │ (Time Series)   │
└─────────┬───────┘    └─────────┬───────┘    └─────────────────┘
          │                      │
          ▼                      ▼
┌─────────────────┐    ┌─────────────────┐
│   FastAPI       │    │   Streamlit UI  │
│   (REST + WS)   │    │  (Map + Charts) │
└─────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- **Docker Desktop** (with Docker Compose)
- **Git**
- **Mapbox Account** (free tier available)

### 1. Clone and Setup

```bash
git clone <repository-url>
cd city-traffic-safety-mvp

# Copy environment file
cp env.example .env

# Edit .env and set your Mapbox token
nano .env
```

### 2. Get Mapbox Token

1. Go to [Mapbox](https://www.mapbox.com/)
2. Sign up for a free account
3. Go to your [Account page](https://account.mapbox.com/access-tokens/)
4. Copy your default public token
5. Paste it in `.env` file: `MAPBOX_TOKEN=your_token_here`

### 3. Configure Camera Data

Edit `data/seed/cameras.json` with your city's camera URLs:

```json
[
  {
    "camera_id": "cam_1",
    "city": "nyc",
    "lat": 40.7589,
    "lon": -73.9851,
    "label": "Times Square",
    "url": "https://your-city-camera-1.jpg"
  }
]
```

**How to find camera URLs:**
- **NYC**: Visit [NYC DOT Traffic Cameras](https://webcams.511ny.org/)
- **Seattle**: Check [SDOT Traffic Cameras](https://www.seattle.gov/transportation/projects-and-programs/programs/traffic-management/real-time-traffic-cameras)
- **Bay Area**: Use [511 Bay Area Cameras](https://511.org/traffic/cameras)

### 4. Add Incident Data

Download a sample incident CSV and place it at `data/incidents/incidents.csv`:

**NYC Open Data:**
1. Go to [NYC Open Data](https://data.cityofnewyork.us/)
2. Search for "Motor Vehicle Collisions"
3. Click "Export" → "CSV"
4. Save as `data/incidents/incidents.csv`

**Chicago Data Portal:**
1. Visit [Chicago Data Portal](https://data.cityofchicago.org/)
2. Search for "Traffic Crashes"
3. Export as CSV

### 5. Launch the System

```bash
# Start all services
make up

# Wait for services to initialize (30-60 seconds)
# Then seed the database
make seed

# Train the prediction model (optional, runs automatically)
make train
```

### 6. Access the Dashboard

- **Streamlit UI**: http://localhost:8501
- **API Documentation**: http://localhost:8000/docs
- **API Health Check**: http://localhost:8000/health

## 📊 What You'll See

### Dashboard Features

1. **Interactive Map**
   - Camera markers (color-coded by risk)
   - Incident markers
   - Real-time updates

2. **Camera Status Panel**
   - Current vehicle counts
   - Breakdown by vehicle type
   - 15-minute predictions

3. **Incident Tracking**
   - Recent incidents table
   - Incident type distribution
   - Geographic clustering

4. **Traffic Trends**
   - Volume over time charts
   - Multi-camera comparison

### API Endpoints

- `GET /cameras` - List all cameras
- `GET /counts` - Traffic count data
- `GET /incidents` - Incident data
- `GET /predict?camera_id=cam_1` - Traffic predictions
- `WebSocket /stream` - Real-time updates

## 🔧 Configuration

### Environment Variables

```bash
# Kafka Configuration
KAFKA_BROKERS=broker:29092

# Database Configuration
POSTGRES_HOST=timescale
POSTGRES_PORT=5432
POSTGRES_DB=traffic
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# Mapbox Configuration (Required)
MAPBOX_TOKEN=your_mapbox_token_here

# Polling Intervals
WEATHER_POLL_MINUTES=10
CAMERA_POLL_SECONDS=10

# City Configuration
CITY_NAME=nyc
```

### Camera Configuration

The system expects camera data in this format:

```json
{
  "camera_id": "unique_id",
  "city": "city_name",
  "lat": 40.7589,
  "lon": -73.9851,
  "label": "Human readable name",
  "url": "https://camera-snapshot-url.jpg"
}
```

### Incident Data Format

CSV should have these columns:
```csv
timestamp,lat,lon,type,severity,description
2024-01-15 08:30:00,40.7589,-73.9851,collision,major,Vehicle collision
```

## 🛠️ Development

### Project Structure

```
city-traffic-safety-mvp/
├── docker-compose.yml          # Service orchestration
├── env.example                 # Environment template
├── Makefile                    # Development commands
├── requirements.txt            # Python dependencies
├── scripts/
│   └── init_db.sql            # Database schema
├── data/
│   ├── seed/cameras.json      # Camera configuration
│   └── incidents/incidents.csv # Incident data
├── services/
│   ├── api/                   # FastAPI backend
│   ├── ui/                    # Streamlit dashboard
│   ├── producer/              # Camera image fetcher
│   ├── cv_worker/             # YOLOv8 detection
│   ├── aggregator/            # 1-minute aggregation
│   ├── incident_worker/       # Incident streaming
│   ├── weather_worker/        # Weather data
│   └── trainer/               # ML model training
├── libs/                      # Shared utilities
└── tests/                     # Unit tests
```

### Available Commands

```bash
make up              # Start all services
make down            # Stop and remove containers
make logs API=1      # View API logs
make seed            # Seed database with sample data
make train           # Train prediction model
make predict         # Test prediction endpoint
make test            # Run unit tests
make clean           # Clean up everything
```

### Adding New Cities

1. **Find Camera URLs**
   - Search your city's DOT website
   - Look for traffic camera pages
   - Find direct image URLs (usually ending in .jpg)

2. **Update Configuration**
   ```bash
   # Edit camera data
   nano data/seed/cameras.json
   
   # Update city name
   echo "CITY_NAME=your_city" >> .env
   ```

3. **Get Incident Data**
   - Find your city's open data portal
   - Download traffic incident/crash data
   - Format as CSV with required columns

### Extending the System

**Add New Data Sources:**
- Create new worker service
- Add Kafka topic
- Update aggregator logic

**Improve Predictions:**
- Add more features to `train_forecast.py`
- Implement model retraining pipeline
- Add uncertainty quantification

**Scale to Cloud:**
- Replace Docker Compose with Kubernetes
- Use managed Kafka (AWS MSK, Confluent Cloud)
- Use managed TimescaleDB (Timescale Cloud)

## 🧪 Testing

```bash
# Run all tests
make test

# Run specific test file
docker compose run --rm api python -m pytest tests/test_schemas.py -v

# Test API endpoints
curl http://localhost:8000/health
curl http://localhost:8000/cameras
curl "http://localhost:8000/predict?camera_id=cam_1"
```

## 🔍 Monitoring

### Service Health

```bash
# Check service status
make status

# View logs
make logs API=1
make logs UI=1
make logs PRODUCER=1
```

### Database Queries

```bash
# Connect to database
docker compose exec timescale psql -U postgres -d traffic

# Check data
SELECT COUNT(*) FROM counts_1min;
SELECT COUNT(*) FROM incidents;
SELECT * FROM camera_meta;
```

## 🚨 Troubleshooting

### Common Issues

**Services won't start:**
```bash
# Check Docker is running
docker --version

# Clean up and restart
make clean
make up
```

**No camera data:**
- Check camera URLs in `data/seed/cameras.json`
- Verify URLs are accessible
- Check producer logs: `make logs PRODUCER=1`

**Map not loading:**
- Verify Mapbox token in `.env`
- Check browser console for errors
- Ensure token has proper permissions

**No predictions:**
- Train the model: `make train`
- Check if there's enough historical data
- Verify trainer logs: `make logs TRAINER=1`

### Logs and Debugging

```bash
# View all logs
make logs

# View specific service
make logs API=1
make logs CV=1
make logs AGG=1

# Check database
docker compose exec timescale psql -U postgres -d traffic -c "SELECT * FROM counts_1min LIMIT 5;"
```

## 🔒 Security & Ethics

### Data Privacy
- **No personal data stored** - only vehicle counts
- **No license plates or faces** - computer vision focuses on vehicle types
- **Public camera feeds only** - respects city DOT terms of service

### Rate Limiting
- **Respectful API usage** - 10-second intervals for camera polling
- **Weather API limits** - 10-minute intervals for weather data
- **No aggressive scraping** - follows robots.txt and rate limits

### Responsible AI
- **Transparent predictions** - confidence intervals provided
- **Human oversight** - predictions are advisory only
- **Bias awareness** - model trained on available data only

## 🚀 Next Steps

### Immediate Improvements
- [ ] Add more camera feeds
- [ ] Implement model retraining
- [ ] Add alerting system
- [ ] Improve risk calculation

### Production Deployment
- [ ] Kubernetes deployment
- [ ] CI/CD pipeline
- [ ] Monitoring and alerting
- [ ] Data backup strategy

### Advanced Features
- [ ] Multi-city support
- [ ] Real-time incident detection
- [ ] Traffic optimization recommendations
- [ ] Integration with city systems

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📞 Support

For questions or issues:
- Check the troubleshooting section
- Review the logs
- Open an issue on GitHub

---

**Built with ❤️ for safer cities**
