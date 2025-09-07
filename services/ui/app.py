"""
Streamlit UI for city traffic safety monitoring.
"""
import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import asyncio
import websockets
import threading
import time
import os
import sys
sys.path.append('/app')

from libs.risk import get_risk_color, get_risk_level


# Page configuration
st.set_page_config(
    page_title="City Traffic Safety Monitor",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API base URL
API_BASE = "http://api:8000"

# WebSocket URL
WS_URL = "ws://api:8000/stream"


def get_cameras():
    """Get camera data from API."""
    try:
        response = requests.get(f"{API_BASE}/cameras")
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Failed to get cameras: {response.status_code}")
            return []
    except Exception as e:
        st.error(f"Error getting cameras: {e}")
        return []


def get_counts(camera_id=None, hours=1):
    """Get traffic counts from API."""
    try:
        start_time = datetime.now() - timedelta(hours=hours)
        
        params = {
            'start': start_time.isoformat(),
            'limit': 1000
        }
        
        if camera_id:
            params['camera_id'] = camera_id
        
        response = requests.get(f"{API_BASE}/counts", params=params)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Failed to get counts: {response.status_code}")
            return []
    except Exception as e:
        st.error(f"Error getting counts: {e}")
        return []


def get_incidents(hours=24):
    """Get incidents from API."""
    try:
        start_time = datetime.now() - timedelta(hours=hours)
        
        params = {
            'start': start_time.isoformat(),
            'limit': 100
        }
        
        response = requests.get(f"{API_BASE}/incidents", params=params)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Failed to get incidents: {response.status_code}")
            return []
    except Exception as e:
        st.error(f"Error getting incidents: {e}")
        return []


def get_prediction(camera_id, horizon=15):
    """Get traffic prediction from API."""
    try:
        params = {
            'camera_id': camera_id,
            'horizon': horizon
        }
        
        response = requests.get(f"{API_BASE}/predict", params=params)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Failed to get prediction: {response.status_code}")
            return None
    except Exception as e:
        st.error(f"Error getting prediction: {e}")
        return None


def create_map(cameras, incidents, selected_camera=None):
    """Create Mapbox map with cameras and incidents."""
    mapbox_token = os.getenv('MAPBOX_TOKEN')
    
    if not mapbox_token or mapbox_token == 'REPLACE_ME':
        st.error("Mapbox token not configured. Please set MAPBOX_TOKEN environment variable.")
        return None
    
    # Prepare camera data
    camera_df = pd.DataFrame(cameras)
    
    # Add risk colors (simplified for demo)
    camera_df['risk_color'] = '#00ff00'  # Default green
    
    # Prepare incident data
    incident_df = pd.DataFrame(incidents) if incidents else pd.DataFrame()
    
    # Create map
    fig = go.Figure()
    
    # Add camera markers
    if not camera_df.empty:
        fig.add_trace(go.Scattermapbox(
            lat=camera_df['lat'],
            lon=camera_df['lon'],
            mode='markers',
            marker=dict(
                size=15,
                color=camera_df['risk_color'],
                opacity=0.8
            ),
            text=camera_df['label'],
            hovertemplate='<b>%{text}</b><br>' +
                         'Lat: %{lat}<br>' +
                         'Lon: %{lon}<br>' +
                         '<extra></extra>',
            name='Cameras'
        ))
    
    # Add incident markers
    if not incident_df.empty:
        fig.add_trace(go.Scattermapbox(
            lat=incident_df['lat'],
            lon=incident_df['lon'],
            mode='markers',
            marker=dict(
                size=10,
                color='red',
                opacity=0.7,
                symbol='triangle-up'
            ),
            text=incident_df['type'],
            hovertemplate='<b>%{text}</b><br>' +
                         'Lat: %{lat}<br>' +
                         'Lon: %{lon}<br>' +
                         '<extra></extra>',
            name='Incidents'
        ))
    
    # Set map layout
    fig.update_layout(
        mapbox=dict(
            accesstoken=mapbox_token,
            style='open-street-map',
            center=dict(
                lat=40.7589 if not camera_df.empty else 40.7589,
                lon=-73.9851 if not camera_df.empty else -73.9851
            ),
            zoom=12
        ),
        margin=dict(r=0, t=0, l=0, b=0),
        height=600
    )
    
    return fig


def main():
    """Main Streamlit app."""
    st.title("🚦 City Traffic Safety Monitor")
    
    # Sidebar
    st.sidebar.title("Controls")
    
    # Refresh button
    if st.sidebar.button("🔄 Refresh Data"):
        st.rerun()
    
    # Time range selector
    time_range = st.sidebar.selectbox(
        "Time Range",
        ["Last Hour", "Last 6 Hours", "Last 24 Hours"],
        index=0
    )
    
    hours_map = {
        "Last Hour": 1,
        "Last 6 Hours": 6,
        "Last 24 Hours": 24
    }
    hours = hours_map[time_range]
    
    # Load data
    with st.spinner("Loading data..."):
        cameras = get_cameras()
        incidents = get_incidents(hours)
        counts = get_counts(hours=hours)
    
    if not cameras:
        st.error("No camera data available. Please check if the services are running.")
        return
    
    # Create two columns
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Traffic Map")
        
        # Create and display map
        map_fig = create_map(cameras, incidents)
        if map_fig:
            st.plotly_chart(map_fig, use_container_width=True)
        else:
            st.info("Map not available - check Mapbox token configuration")
    
    with col2:
        st.subheader("Camera Status")
        
        # Display camera information
        for camera in cameras:
            with st.expander(f"📹 {camera['label']}"):
                st.write(f"**ID:** {camera['camera_id']}")
                st.write(f"**Location:** {camera['lat']:.4f}, {camera['lon']:.4f}")
                
                # Get recent counts for this camera
                camera_counts = [c for c in counts if c['camera_id'] == camera['camera_id']]
                
                if camera_counts:
                    latest_count = camera_counts[0]
                    st.write(f"**Latest Count:** {latest_count['total_vehicles']} vehicles")
                    st.write(f"**Breakdown:** {latest_count['car']} cars, {latest_count['bus']} buses, {latest_count['truck']} trucks, {latest_count['bike']} bikes, {latest_count['person']} people")
                    
                    # Get prediction
                    if st.button(f"Predict {camera['camera_id']}", key=f"predict_{camera['camera_id']}"):
                        with st.spinner("Getting prediction..."):
                            prediction = get_prediction(camera['camera_id'])
                            
                            if prediction and 'predictions' in prediction:
                                st.write("**15-Minute Forecast:**")
                                for pred in prediction['predictions']:
                                    st.write(f"- {pred['horizon_minutes']} min: {pred['volume_pred']:.1f} vehicles (risk: {pred['risk']:.2f})")
                            else:
                                st.error("No prediction available")
                else:
                    st.write("**Status:** No recent data")
    
    # Incidents section
    st.subheader("Recent Incidents")
    
    if incidents:
        incident_df = pd.DataFrame(incidents)
        incident_df['ts'] = pd.to_datetime(incident_df['ts'])
        
        # Display incidents table
        st.dataframe(
            incident_df[['ts', 'type', 'severity', 'lat', 'lon']].head(10),
            use_container_width=True
        )
        
        # Incidents by type
        if len(incidents) > 1:
            st.subheader("Incidents by Type")
            type_counts = incident_df['type'].value_counts()
            fig = px.pie(values=type_counts.values, names=type_counts.index)
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No recent incidents")
    
    # Traffic trends
    if counts:
        st.subheader("Traffic Trends")
        
        # Convert to DataFrame
        counts_df = pd.DataFrame(counts)
        counts_df['ts'] = pd.to_datetime(counts_df['ts'])
        
        # Group by camera and time
        camera_trends = counts_df.groupby(['camera_id', 'ts'])['total_vehicles'].sum().reset_index()
        
        # Create line chart
        fig = px.line(
            camera_trends,
            x='ts',
            y='total_vehicles',
            color='camera_id',
            title='Vehicle Count Over Time'
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Footer
    st.markdown("---")
    st.markdown("**City Traffic Safety MVP** - Real-time monitoring and prediction system")


if __name__ == "__main__":
    main()
