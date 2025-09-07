# City Traffic Safety MVP - Run Instructions

## Quick Start

### 1. Prerequisites

- Docker and Docker Compose installed
- At least 4GB RAM available
- At least 10GB disk space available

### 2. Setup

```bash
# Clone and navigate to project
cd /Users/soumyadipsarkar/city-traffic-safety-mvp

# Copy environment file
cp .env.example .env

# Edit .env file with your configuration
# - Set MAPBOX_TOKEN (required for UI)
# - Verify DATA_ROOT path exists
# - Verify COLLISIONS_CSV_PATH points to NYC collisions CSV
```

### 3. Download Data

```bash
# Download NYC collisions CSV
curl -o "data/Motor_Vehicle_Collisions_-_Crashes.csv" "https://data.cityofnewyork.us/api/views/h9gi-nx95/rows.csv?accessType=DOWNLOAD"
```

### 4. Run Complete System

```bash
# Start everything with one command
make run
```

This will:
1. Initialize the database
2. Create Kafka topics
3. Load collisions data
4. Backfill weather data
5. Start all services

### 5. Access the Application

- **UI**: http://localhost:8501
- **API**: http://localhost:8000
- **API Health**: http://localhost:8000/health

## Manual Step-by-Step

### 1. Database Setup

```bash
# Start TimescaleDB
docker compose up -d timescaledb

# Wait for database to be ready
sleep 10

# Initialize database schema
make db-init
```

### 2. Kafka Setup

```bash
# Start Kafka
docker compose up -d kafka

# Wait for Kafka to be ready
sleep 15

# Create topics
make topics
```

### 3. Load Historical Data

```bash
# Load collisions data
make load-collisions

# Load weather data
make weather-backfill
```

### 4. Start Services

```bash
# Start replay producer
docker compose up -d replay_producer

# Start CV worker
docker compose up -d cv_worker

# Start aggregator
docker compose up -d aggregator

# Start API
docker compose up -d api

# Start UI
docker compose up -d ui
```

## Verification

### Check Services

```bash
# Check all services are running
docker compose ps

# Check logs
make logs

# Check specific service logs
make logs API=1
make logs UI=1
make logs REPLAY=1
```

### Test Data Flow

```bash
# Check camera frames are being produced
docker compose logs replay_producer | tail -10

# Check CV detections are being generated
docker compose logs cv_worker | tail -10

# Check counts are being aggregated
docker compose logs aggregator | tail -10
```

### Test API

```bash
# Test API health
curl http://localhost:8000/health

# Test API endpoints
curl http://localhost:8000/cameras
curl http://localhost:8000/counts
curl http://localhost:8000/incidents
```

### Test Database

```bash
# Check data is being written
psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT COUNT(*) FROM counts_1min;"
psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT COUNT(*) FROM predictions;"
```

## Troubleshooting

### Common Issues

1. **Database connection fails**:
   ```bash
   # Check TimescaleDB is running
   docker compose ps timescaledb
   
   # Check database logs
   docker compose logs timescaledb
   ```

2. **Kafka topics not created**:
   ```bash
   # Check Kafka is running
   docker compose ps kafka
   
   # Check Kafka logs
   docker compose logs kafka
   
   # Manually create topics
   make topics
   ```

3. **No camera data**:
   ```bash
   # Check DATA_ROOT path exists
   ls -la /Users/soumyadipsarkar/city-traffic-safety-mvp/2018-9-18_2018-9-20
   
   # Check replay producer logs
   docker compose logs replay_producer
   ```

4. **UI not loading**:
   ```bash
   # Check Mapbox token is set
   grep MAPBOX_TOKEN .env
   
   # Check API is running
   curl http://localhost:8000/health
   
   # Check UI logs
   docker compose logs ui
   ```

### Validation

```bash
# Run complete validation
python scripts/validate_data.py

# Test individual components
curl -I http://207.251.86.238/cctv200.jpg
curl "https://api.open-meteo.com/v1/forecast?latitude=40.7549&longitude=-73.9840&current=temperature_2m,precipitation,wind_speed_10m,visibility&timezone=auto"
curl "https://data.cityofnewyork.us/resource/h9gi-nx95.json?$limit=5&$order=crash_date%20DESC"
```

## Stopping the System

```bash
# Stop all services
docker compose down

# Stop and remove volumes (clears all data)
docker compose down -v

# Clean up everything
make clean
```

## Development

### Local Development

```bash
# Start only infrastructure
make dev-up

# Run tests
make test

# Check status
make status
```

### Adding New Cameras

```bash
# Geocode camera locations
python scripts/geocode_cameras.py
```

## Production Considerations

### Scaling

- **CV Workers**: Scale horizontally for more cameras
- **Kafka**: Use multiple brokers for high throughput
- **Database**: Use read replicas for query performance

### Monitoring

- **Logs**: Use centralized logging (ELK stack)
- **Metrics**: Use Prometheus + Grafana
- **Alerts**: Set up alerts for service failures

### Backup

- **Database**: Regular pg_dump backups
- **Kafka**: Topic replication across brokers
- **Configuration**: Version control all configs

## Support

- **Documentation**: Check `docs/` directory
- **Validation**: Run `scripts/validate_data.py`
- **Logs**: Use `make logs` to check service logs
- **Health**: Use `make status` to check service status
