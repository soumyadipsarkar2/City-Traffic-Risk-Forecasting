# 🔄 City Traffic Safety MVP - Data Flow Diagram

## Core Data Flow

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

## Detailed Component Connections

### 1. Camera Processing Pipeline
```
Public Camera URLs
        │
        ▼
┌─────────────────┐
│   Producer      │ ←─── Every 10 seconds
│   Service       │
└─────────┬───────┘
          │ Base64 encoded images
          ▼
┌─────────────────┐
│ Kafka Topic:    │
│ camera_frames   │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   CV Worker     │ ←─── YOLOv8 detection
│   Service       │
└─────────┬───────┘
          │ Vehicle counts
          ▼
┌─────────────────┐
│ Kafka Topic:    │
│ cv_detections   │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   Aggregator    │ ←─── 1-minute windows
│   Service       │
└─────────┬───────┘
          │ Aggregated counts + risk
          ▼
┌─────────────────┐
│ Kafka Topic:    │
│ counts_1min     │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   TimescaleDB   │ ←─── Time-series storage
│   Database      │
└─────────────────┘
```

### 2. Incident Processing Pipeline
```
Incident CSV File
        │
        ▼
┌─────────────────┐
│ Incident Worker │ ←─── Every 30-60 seconds
│   Service       │
└─────────┬───────┘
          │ Incident data
          ▼
┌─────────────────┐
│ Kafka Topic:    │
│ incidents_raw   │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   Aggregator    │ ←─── Risk calculation
│   Service       │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   TimescaleDB   │ ←─── Incident storage
│   Database      │
└─────────────────┘
```

### 3. Weather Processing Pipeline
```
Open-Meteo API
        │
        ▼
┌─────────────────┐
│ Weather Worker  │ ←─── Every 10 minutes
│   Service       │
└─────────┬───────┘
          │ Weather data
          ▼
┌─────────────────┐
│ Kafka Topic:    │
│ weather_now     │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   Aggregator    │ ←─── Risk factors
│   Service       │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   TimescaleDB   │ ←─── Weather storage
│   Database      │
└─────────────────┘
```

### 4. API & Dashboard Pipeline
```
TimescaleDB
        │
        ▼
┌─────────────────┐
│   FastAPI       │ ←─── REST endpoints
│   Backend       │
└─────────┬───────┘
          │
          ▼
┌─────────────────┐
│   Streamlit     │ ←─── Interactive dashboard
│   Dashboard     │
└─────────────────┘
```

### 5. Real-time Updates Pipeline
```
Kafka (counts_1min)
        │
        ▼
┌─────────────────┐
│   FastAPI       │ ←─── WebSocket consumer
│   WebSocket     │
└─────────┬───────┘
          │ Real-time updates
          ▼
┌─────────────────┐
│   Streamlit     │ ←─── Live dashboard
│   Dashboard     │
└─────────────────┘
```

### 6. Machine Learning Pipeline
```
TimescaleDB (Historical Data)
        │
        ▼
┌─────────────────┐
│   Trainer       │ ←─── Feature engineering
│   Service       │
└─────────┬───────┘
          │ Trained model
          ▼
┌─────────────────┐
│   Predictor     │ ←─── LightGBM model
│   Service       │
└─────────┬───────┘
          │ Predictions
          ▼
┌─────────────────┐
│   FastAPI       │ ←─── /predict endpoint
│   Backend       │
└─────────────────┘
```

## 🔗 Key Data Transformations

### Camera Image → Vehicle Counts
```
HTTP GET → Base64 → Kafka → YOLOv8 → Vehicle Detection → Counts
```

### Raw Counts → Aggregated Data
```
Individual Detections → 1-min Windows → Risk Calculation → Database
```

### Historical Data → Predictions
```
Time-series Data → Feature Engineering → LightGBM → 15-min Forecast
```

### Database → Dashboard
```
SQL Queries → REST API → WebSocket → Real-time UI Updates
```

## 📊 Message Flow Summary

| Source | Topic | Consumer | Output |
|--------|-------|----------|--------|
| Camera URLs | camera_frames | CV Worker | cv_detections |
| CV Worker | cv_detections | Aggregator | counts_1min |
| Incident CSV | incidents_raw | Aggregator | Database |
| Weather API | weather_now | Aggregator | Database |
| Aggregator | counts_1min | API | WebSocket |
| Database | - | Trainer | ML Model |
| ML Model | - | API | Predictions |

## 🌐 Service Dependencies

```
Zookeeper → Kafka → All Workers
TimescaleDB → API → Dashboard
Kafka → API → WebSocket → Dashboard
Database → Trainer → Predictor → API
```

This data flow ensures **real-time processing**, **scalable architecture**, and **seamless user experience**! 🚀
