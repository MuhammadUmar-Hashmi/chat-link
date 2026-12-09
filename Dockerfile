# Dockerfile — tells Railway how to build and run the ChatLink server
#
# Railway builds this image, runs the container, and exposes $PORT.
# The server reads $PORT at startup so it binds to the right port.

FROM python:3.11-slim

# Working directory inside the container
WORKDIR /app

# Copy server files
COPY server/server.py .
COPY server/db.py     .
COPY server/requirements.txt .

# Install dependencies (none needed, but good practice)
RUN pip install --no-cache-dir -r requirements.txt

# Railway injects $PORT — the server reads it via os.environ.get("PORT", 5000)
CMD ["python", "server.py"]
