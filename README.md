# Elevation Service

A high-performance microservice for retrieving elevation data from GeoTIFF tiles stored in S3, fully compatible with the Google Elevation API format.

**Data Source**: Elevation data is sourced from [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) - a public dataset that combines multiple DEM sources including SRTM, ASTER GDEM, ETOPO1, and others to provide global elevation data at 30m resolution and local elevation data at up to 2m resolution. See [Tilezen/Joerd data sources](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md) for detailed information about the underlying datasets.

## Features

- **Tile Caching**: Automatically caches tiles locally to reduce S3 requests
- **Google API Compatible**: REST API identical to Google Elevation API format
- **Docker Ready**: Fully containerized with Docker and docker-compose

## Quick Start

### Using Docker Compose (Recommended)

1. Clone the repository and navigate to the project directory
2. Start the service:
   ```bash
   docker-compose up -d
   ```

3. **Optional**: Configure environment variables:
   ```bash
   cp .env.example .env
   # Edit .env to customize LOG_LEVEL, CACHE_DIR, etc.
   ```

The service will be available at `http://localhost:8010`

### Local Development

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the service:
   ```bash
   python app.py
   ```



## API Usage

### GET /elevation

Get elevation data for one or more locations using query parameters (Google API compatible):

```bash
# Single location
curl "http://localhost:8010/elevation?locations=40.714728,-73.998672"

# Multiple locations
curl "http://localhost:8010/elevation?locations=40.714728,-73.998672|40.758896,-73.985130"

# Ocean depth example
curl "http://localhost:8010/elevation?locations=0,0"
```

### POST /elevation

Get elevation data using JSON payload:

```bash
curl -X POST "http://localhost:8010/elevation" \
  -H "Content-Type: application/json" \
  -d '{
    "locations": [
      {"lat": 40.714728, "lng": -73.998672},
      {"lat": 40.758896, "lng": -73.985130}
    ]
  }'
```

### Response Format

Both endpoints return the same format:

```json
{
  "results": [
    {
      "elevation": 10.5,
      "location": {"lat": 40.714728, "lng": -73.998672},
      "resolution": 30.0
    }
  ],
  "status": "OK"
}
```

## Configuration

### Environment Variables

- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) - default: INFO
- `CACHE_DIR`: Local cache directory (default: tile_cache)
- `BUCKET_NAME`: S3 bucket name (default: elevation-tiles-prod)


## License

MIT License
