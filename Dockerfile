# Stage 1: Build dependencies and install them
FROM python:3.9 AS builder

# Upgrade pip and install build essentials
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    g++ \
    libssl-dev \
    libffi-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN python -m pip install --upgrade pip setuptools wheel

# Copy requirements.txt and install dependencies
COPY requirements.txt /app/

# Install numpy first with wheel, then other packages
RUN pip install --upgrade pip setuptools wheel && \
    pip install --no-cache-dir numpy==1.24.0 && \
    pip install --no-cache-dir --prefer-binary -r requirements.txt && \
    pip install --no-cache-dir pandas==1.5.3

# Stage 2: Create the final image
FROM python:3.9-slim

WORKDIR /app

# Copy installed dependencies from the builder stage
COPY --from=builder /usr/local/lib/python3.9/site-packages /usr/local/lib/python3.9/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy the application code and credentials
COPY mews-project-firebase-adminsdk-fbsvc-fc33822d8c.json /app/mews-project-firebase-adminsdk-fbsvc-fc33822d8c.json
COPY . /app/

# Set environment variables
ENV FIREBASE_ADMINSDK="/app/mews-project-firebase-adminsdk-fbsvc-fc33822d8c.json"

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]