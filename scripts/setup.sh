#!/bin/bash

# City Traffic Safety MVP Setup Script

echo "🚦 City Traffic Safety MVP Setup"
echo "================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker Desktop and try again."
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp env.example .env
    echo "⚠️  Please edit .env file and set your MAPBOX_TOKEN"
    echo "   Get a free token at: https://www.mapbox.com/"
    read -p "Press Enter after setting your Mapbox token..."
fi

# Check if Mapbox token is set
if grep -q "REPLACE_ME" .env; then
    echo "⚠️  Please set your MAPBOX_TOKEN in .env file"
    echo "   Get a free token at: https://www.mapbox.com/"
    exit 1
fi

echo "🐳 Starting services..."
docker compose up -d

echo "⏳ Waiting for services to initialize..."
sleep 30

echo "🌱 Seeding database..."
make seed

echo "🧠 Training prediction model..."
make train

echo "✅ Setup complete!"
echo ""
echo "🌐 Access your dashboard:"
echo "   Streamlit UI: http://localhost:8501"
echo "   API Docs: http://localhost:8000/docs"
echo "   Health Check: http://localhost:8000/health"
echo ""
echo "📊 What to expect:"
echo "   - Camera markers on the map"
echo "   - Traffic counts updating every minute"
echo "   - Incident data from CSV"
echo "   - Weather data from Open-Meteo"
echo ""
echo "🔧 Useful commands:"
echo "   make logs          # View all logs"
echo "   make logs API=1    # View API logs"
echo "   make predict       # Test prediction"
echo "   make down          # Stop services"
