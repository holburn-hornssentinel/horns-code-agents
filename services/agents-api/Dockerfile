# Multi-stage Dockerfile for Horns Agent Framework
# Base stage: System dependencies
FROM python:3.12-slim AS base

# Install system dependencies required by Playwright
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    ca-certificates \
    fonts-liberation \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libatspi2.0-0 \
    libcairo2 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libexpat1 \
    libgbm1 \
    libglib2.0-0 \
    libnspr4 \
    libnss3 \
    libpango-1.0-0 \
    libx11-6 \
    libxcb1 \
    libxcomposite1 \
    libxdamage1 \
    libxext6 \
    libxfixes3 \
    libxkbcommon0 \
    libxrandr2 \
    xvfb \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies stage: Install Python packages and Playwright browsers
FROM base AS deps

# Copy dependency files and minimal source for package installation
COPY pyproject.toml README.md ./
COPY horns_agents/__init__.py ./horns_agents/__init__.py

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# Create non-root user BEFORE installing Playwright browsers
RUN useradd -m -u 1000 horns && \
    chown -R horns:horns /app

USER horns

# Install Playwright browsers as the horns user
RUN playwright install chromium

# Production stage: Copy application code
FROM deps AS production

# Already running as horns user from deps stage
# Copy application code (need to be root briefly)
USER root
COPY --chown=horns:horns horns_agents ./horns_agents

# Install the application
RUN pip install --no-cache-dir .

USER horns

# Set environment defaults
ENV HORNS_BROWSER_HEADLESS=true
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["horns-agents"]
CMD ["--help"]

# Development stage: Install dev dependencies and mount code
FROM deps AS dev

# Already running as horns user from deps stage
# Switch to root to copy files and install
USER root

# Copy application code for development
COPY --chown=horns:horns . .

# Install dev dependencies
RUN pip install --no-cache-dir ".[dev]"

# Install in editable mode for development
RUN pip install --no-cache-dir -e .

USER horns

ENV HORNS_BROWSER_HEADLESS=true
ENV PYTHONUNBUFFERED=1

# Default to shell for development
CMD ["/bin/bash"]
