# NYC Taxi Marimo - Docker Image
# Provides a complete environment for running the notebooks

FROM python:3.12-slim

# Install system dependencies for geospatial libraries
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgdal-dev \
    libgeos-dev \
    libproj-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency management
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Set working directory
WORKDIR /app

# Copy project files
COPY pyproject.toml .
COPY utils/ ./utils/
COPY notebooks/ ./notebooks/
COPY data/ ./data/

# Install dependencies with uv
RUN uv pip install --system -e ".[dev]"

# Create non-root user for security
RUN useradd -m -u 1000 marimo
RUN chown -R marimo:marimo /app
USER marimo

# Expose Marimo port
EXPOSE 2718

# Default command: run Marimo in edit mode
# Use --host 0.0.0.0 to allow external connections
CMD ["marimo", "edit", "--host", "0.0.0.0", "--port", "2718", "notebooks/"]
