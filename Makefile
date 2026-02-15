.PHONY: help install notebook export docker-build docker-up docker-down clean

install:
	uv sync

install-dev:
	uv sync --dev

notebook:
	uv run marimo edit notebooks/

nb-01:
	uv run marimo edit notebooks/01_marimo_fundamentals.py

nb-02:
	uv run marimo edit notebooks/02_data_loading.py

nb-03:
	uv run marimo edit notebooks/03_yellow_green_eda.py

nb-04:
	uv run marimo edit notebooks/04_hvfhs_deep_dive.py

nb-05:
	uv run marimo edit notebooks/05_summary.py

EXPORT_DIR := public

export:
	@mkdir -p $(EXPORT_DIR)
	@echo "Exporting notebooks to HTML..."
	@for nb in notebooks/*.py; do \
		name=$$(basename $$nb .py); \
		echo "  Exporting $$name..."; \
		uv run marimo export html "$$nb" -o "$(EXPORT_DIR)/$$name.html" --include-code; \
	done
	@echo "Creating index page..."
	@echo '<!DOCTYPE html><html><head><title>NYC Taxi Marimo</title></head><body>' > $(EXPORT_DIR)/index.html
	@echo '<h1>NYC Taxi Marimo Notebooks</h1><ul>' >> $(EXPORT_DIR)/index.html
	@for nb in notebooks/*.py; do \
		name=$$(basename $$nb .py); \
		echo "<li><a href=\"$$name.html\">$$name</a></li>" >> $(EXPORT_DIR)/index.html; \
	done
	@echo '</ul></body></html>' >> $(EXPORT_DIR)/index.html
	@echo "Export complete! Files in $(EXPORT_DIR)/"

export-wasm:
	@mkdir -p $(EXPORT_DIR)/wasm
	@echo "Exporting notebooks to WASM (this may take a while)..."
	@for nb in notebooks/*.py; do \
		name=$$(basename $$nb .py); \
		echo "  Exporting $$name..."; \
		uv run marimo export html-wasm "$$nb" -o "$(EXPORT_DIR)/wasm/$$name.html"; \
	done
	@echo "WASM export complete! Files in $(EXPORT_DIR)/wasm/"

docker-build:
	docker build -t nyc-taxi-marimo -f docker/Dockerfile .

docker-up:
	docker compose -f docker/docker-compose.yaml up

docker-up-detached:
	docker compose -f docker/docker-compose.yaml up -d

docker-down:
	docker compose -f docker/docker-compose.yaml down

docker-logs:
	docker compose -f docker/docker-compose.yaml logs -f

download-zones:
	@mkdir -p data/taxi_zones
	@echo "Downloading taxi zone shapefile..."
	curl -L "https://s3.amazonaws.com/nyc-tlc/misc/taxi_zones.zip" -o data/taxi_zones.zip
	@echo "Extracting..."
	unzip -o data/taxi_zones.zip -d data/taxi_zones/
	rm data/taxi_zones.zip
	@echo "Downloading zone lookup CSV..."
	curl -L "https://s3.amazonaws.com/nyc-tlc/misc/taxi+_zone_lookup.csv" -o data/taxi_zone_lookup.csv
	@echo "Done! Zone data in data/taxi_zones/"

lint:
	uv run ruff check .

format:
	uv run ruff format .

clean:
	rm -rf $(EXPORT_DIR)
	rm -rf .ruff_cache
	rm -rf __pycache__
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
