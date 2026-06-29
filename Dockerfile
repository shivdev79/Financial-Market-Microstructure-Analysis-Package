# Use official lightweight Python base image
FROM python:3.10-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Set the working directory inside the container
WORKDIR /app

# Install system dependencies required for clean builds
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file first to optimize layer caching
COPY requirements.txt .

# Install Python packages
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application source code
COPY . .

# Ensure output directory exists
RUN mkdir -p outputs

# Run the initial data pipeline to pre-generate CSVs, charts, and maps
RUN python main.py

# Expose Flask web port
EXPOSE 5000

# Start command
CMD ["python", "app.py"]
