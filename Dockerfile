# Stage 1: Build dependencies and install them
FROM python:3.9-slim AS builder

WORKDIR /app

# Copy requirements.txt and install dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: Create the final image
FROM python:3.9-slim

WORKDIR /app

# Copy installed dependencies from the builder stage
COPY --from=builder /usr/local/lib/python3.9/site-packages /usr/local/lib/python3.9/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy the application code and credentials
COPY firebase-credentials.json /app/firebase-credentials.json
COPY . /app/

# Set environment variables
ENV FIREBASE_ADMINSDK="/app/firebase-credentials.json"

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]