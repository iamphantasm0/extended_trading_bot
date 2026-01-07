# Extended Trading Bot - Docker Image
FROM python:3.12-slim

# Install build dependencies for fastecdsa/lru-dict
RUN apt-get update && apt-get install -y \
    gcc \
    libgmp-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first (for layer caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY main.py .
COPY src/ ./src/

# Run the bot
CMD ["python", "main.py"]

