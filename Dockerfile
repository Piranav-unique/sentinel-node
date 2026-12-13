# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV SENTINEL_LOG_DIR=/app/logs
ENV SENTINEL_REMEDIATIONS_DIR=/app/remediations

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    portaudio19-dev \
    libasound2-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Ensure logs and remediations directories exist
RUN mkdir -p /app/logs /app/remediations

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "sentinel_api:app", "--host", "0.0.0.0", "--port", "8000"]
