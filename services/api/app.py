"""
FastAPI backend for city traffic safety MVP.
"""
import os
import sys
import json
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
import sys
sys.path.append('/app')

from libs.kafka_utils import get_consumer, safe_commit
from libs.schemas import CameraMeta, Count1Min, Incident, Prediction, APIResponse, WebSocketMessage
from libs.geo import get_city_bounds
from db import get_db_connection
from ws_manager import WebSocketManager
from sqlalchemy import text


# Initialize FastAPI app
app = FastAPI(
    title="City Traffic Safety API",
    description="API for traffic monitoring and safety prediction",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket manager
ws_manager = WebSocketManager()

# Database connection
db_engine = get_db_connection()


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/cameras", response_model=List[CameraMeta])
async def get_cameras():
    """Get all camera metadata."""
    try:
        with db_engine.connect() as conn:
            result = conn.execute(text("""
                SELECT camera_id, city, lat, lon, label
                FROM camera_meta
                ORDER BY camera_id
            """))
            
            cameras = []
            for row in result:
                cameras.append(CameraMeta(
                    camera_id=row[0],
                    city=row[1],
                    lat=row[2],
                    lon=row[3],
                    label=row[4]
                ))
            
            return cameras
            
    except Exception as e:
        logger.error(f"Failed to get cameras: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/counts")
async def get_counts(
    camera_id: Optional[str] = Query(None, description="Filter by camera ID"),
    start: Optional[datetime] = Query(None, description="Start time"),
    end: Optional[datetime] = Query(None, description="End time"),
    limit: int = Query(100, description="Maximum number of results")
):
    """Get traffic counts."""
    try:
        query = """
            SELECT ts, city, camera_id, car, bus, truck, bike, person
            FROM counts_1min
            WHERE 1=1
        """
        params = {}
        
        if camera_id:
            query += " AND camera_id = :camera_id"
            params['camera_id'] = camera_id
        
        if start:
            query += " AND ts >= :start"
            params['start'] = start
        
        if end:
            query += " AND ts <= :end"
            params['end'] = end
        
        query += " ORDER BY ts DESC LIMIT :limit"
        params['limit'] = limit
        
        with db_engine.connect() as conn:
            result = conn.execute(text(query), params)
            
            counts = []
            for row in result:
                total_vehicles = (row[3] or 0) + (row[4] or 0) + (row[5] or 0) + (row[6] or 0)
                counts.append({
                    'ts': row[0].isoformat(),
                    'city': row[1],
                    'camera_id': row[2],
                    'car': row[3],
                    'bus': row[4],
                    'truck': row[5],
                    'bike': row[6],
                    'person': row[7],
                    'total_vehicles': total_vehicles
                })
            
            return counts
            
    except Exception as e:
        logger.error(f"Failed to get counts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/incidents")
async def get_incidents(
    start: Optional[datetime] = Query(None, description="Start time"),
    end: Optional[datetime] = Query(None, description="End time"),
    bbox: Optional[str] = Query(None, description="Bounding box (min_lat,min_lon,max_lat,max_lon)"),
    limit: int = Query(100, description="Maximum number of results")
):
    """Get traffic incidents."""
    try:
        query = """
            SELECT ts, city, lat, lon, type, severity, source, text
            FROM incidents
            WHERE 1=1
        """
        params = {}
        
        if start:
            query += " AND ts >= :start"
            params['start'] = start
        
        if end:
            query += " AND ts <= :end"
            params['end'] = end
        
        if bbox:
            try:
                min_lat, min_lon, max_lat, max_lon = map(float, bbox.split(','))
                query += " AND lat BETWEEN :min_lat AND :max_lat AND lon BETWEEN :min_lon AND :max_lon"
                params.update({
                    'min_lat': min_lat,
                    'max_lat': max_lat,
                    'min_lon': min_lon,
                    'max_lon': max_lon
                })
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid bbox format")
        
        query += " ORDER BY ts DESC LIMIT :limit"
        params['limit'] = limit
        
        with db_engine.connect() as conn:
            result = conn.execute(text(query), params)
            
            incidents = []
            for row in result:
                incidents.append({
                    'ts': row[0].isoformat(),
                    'city': row[1],
                    'lat': row[2],
                    'lon': row[3],
                    'type': row[4],
                    'severity': row[5],
                    'source': row[6],
                    'text': row[7]
                })
            
            return incidents
            
    except Exception as e:
        logger.error(f"Failed to get incidents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/predict")
async def predict_traffic(
    camera_id: str = Query(..., description="Camera ID"),
    horizon: int = Query(15, description="Prediction horizon in minutes")
):
    """Get traffic volume prediction."""
    try:
        # Import predictor
        from services.trainer.predict import predict_traffic_volume
        
        result = predict_traffic_volume(camera_id, horizon)
        
        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])
        
        return result
        
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/upsert_camera")
async def upsert_camera(camera: CameraMeta):
    """Upsert camera metadata."""
    try:
        with db_engine.connect() as conn:
            conn.execute(text("""
                INSERT INTO camera_meta (camera_id, city, lat, lon, label)
                VALUES (:camera_id, :city, :lat, :lon, :label)
                ON CONFLICT (camera_id) DO UPDATE SET
                    city = EXCLUDED.city,
                    lat = EXCLUDED.lat,
                    lon = EXCLUDED.lon,
                    label = EXCLUDED.label
            """), camera.dict())
            
            conn.commit()
        
        return {"success": True, "message": f"Camera {camera.camera_id} upserted"}
        
    except Exception as e:
        logger.error(f"Failed to upsert camera: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/incident")
async def add_incident(incident: Incident):
    """Add incident manually."""
    try:
        with db_engine.connect() as conn:
            conn.execute(text("""
                INSERT INTO incidents (ts, city, lat, lon, type, severity, source, text)
                VALUES (:ts, :city, :lat, :lon, :type, :severity, :source, :text)
            """), incident.dict())
            
            conn.commit()
        
        return {"success": True, "message": "Incident added"}
        
    except Exception as e:
        logger.error(f"Failed to add incident: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.websocket("/stream")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await ws_manager.connect(websocket)
    
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


async def kafka_consumer():
    """Background task to consume Kafka messages and broadcast via WebSocket."""
    consumer = get_consumer('counts_1min', 'api_websocket_group')
    
    for message in consumer:
        try:
            data = message.value
            
            # Create WebSocket message
            ws_message = WebSocketMessage(
                type='count_update',
                data=data
            )
            
            # Broadcast to all connected clients
            await ws_manager.broadcast(ws_message.dict())
            
            # Commit offset
            safe_commit(consumer)
            
        except Exception as e:
            logger.error(f"Error processing Kafka message: {e}")
            continue


@app.on_event("startup")
async def startup_event():
    """Startup event handler."""
    logger.info("Starting API server")
    
    # Start Kafka consumer in background (commented out for now)
    # asyncio.create_task(kafka_consumer())


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown event handler."""
    logger.info("Shutting down API server")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
