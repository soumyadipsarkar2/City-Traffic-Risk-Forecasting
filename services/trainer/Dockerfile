FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY libs/ ./libs/
COPY services/trainer/ ./services/trainer/

# Create models directory
RUN mkdir -p /app/models

# Set Python path
ENV PYTHONPATH=/app

# Run the application
CMD ["python", "services/trainer/train_forecast.py"]
