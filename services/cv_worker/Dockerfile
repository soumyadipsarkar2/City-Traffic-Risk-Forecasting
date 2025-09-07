FROM python:3.11-slim

# Install system dependencies for OpenCV and YOLO
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    gcc \
    g++ \
    libglib2.0-0 \
    libgthread-2.0-0 \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Set environment variable for headless OpenCV
ENV OPENCV_IO_ENABLE_OPENEXR=1
ENV QT_QPA_PLATFORM=offscreen

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY libs/ ./libs/
COPY services/cv_worker/ ./

# Set Python path
ENV PYTHONPATH=/app

# Run the application
CMD ["python", "main.py"]
