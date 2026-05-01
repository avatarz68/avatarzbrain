FROM python:3.11-slim

# Metadata
LABEL maintainer="AVATARZBRAIN"
LABEL description="AVATARZBRAIN - Lokales Second Brain mit 1B Multimodalem LLM"

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    wget \
    curl \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt requirements_advanced.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir -r requirements_advanced.txt

# Copy application
COPY src/ ./src/
COPY data/ ./data/

# Create necessary directories
RUN mkdir -p ./data/models \
    ./data/skills \
    ./data/queries \
    ./data/vision \
    ./data/audio \
    ./data/rag \
    ./data/knowledge_graph \
    ./data/monitoring \
    ./logs

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV LOG_LEVEL=INFO

# Run application
CMD ["python", "-m", "uvicorn", "src.web_interface:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
