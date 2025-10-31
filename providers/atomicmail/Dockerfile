FROM debian:stable-slim

# Ensure noninteractive and basic deps
ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install Python, Playwright dependencies, and Tesseract OCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip ca-certificates curl git \
    tesseract-ocr \
    # Dependencies for Playwright Chromium
    libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 \
    libdbus-1-3 libdrm2 libxkbcommon0 libatspi2.0-0 libx11-6 \
    libxcomposite1 libxdamage1 libxext6 libxfixes3 libxrandr2 \
    libgbm1 libpango-1.0-0 libcairo2 libasound2 fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy and install dependencies if provided
COPY requirements.txt /app/requirements.txt
RUN if [ -s requirements.txt ]; then \
    pip3 install --no-cache-dir --break-system-packages -r requirements.txt && \
    python3 -m playwright install chromium; \
fi

# Copy app
COPY . /app

# Create artifacts dir if not mounted
RUN mkdir -p /app/artifacts

ENTRYPOINT ["python3", "/app/main.py"]