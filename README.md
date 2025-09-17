# Elevation Service

A microservice for retrieving elevation data from GeoTIFF tiles stored in S3, compatible with the Google Elevation API format.

## Features

- **Tile Caching**: Automatically caches tiles locally to reduce S3 requests
- **Google API Compatible**: REST API similar to Google Elevation API
- **OpenStreetMap Tiles**: Uses OSM tile numbering system
- **Docker Ready**: Fully containerized with Docker and docker-compose
- **Async Processing**: Built with FastAPI for high performance
- **Error Handling**: Comprehensive error handling and logging

## Quick Start

### Using Docker Compose (Recommended)

1. Clone the repository and navigate to the project directory
2. Start the service:
   ```bash
   docker-compose up -d
   ```

**Optional**: For S3 tile downloads, copy and configure AWS credentials:
```bash
cp .env.example .env
# Edit .env with your AWS credentials (uncomment and set AWS_* variables)
```

The service will be available at `http://localhost:8000`

### Local Development

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the service:
   ```bash
   python app.py
   ```

**Optional**: Set up AWS credentials for S3 tile downloads (one of the following):
   - Environment variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
   - AWS credentials file (`~/.aws/credentials`)
   - IAM role (if running on EC2)

**Local Mode**: Set `LOCAL_MODE=true` to disable S3 and use only cached tiles.

## API Usage

### GET /elevation

Get elevation data for one or more locations using query parameters (Google API compatible):

```bash
# Single location
curl "http://localhost:8000/elevation?locations=40.714728,-73.998672"

# Multiple locations
curl "http://localhost:8000/elevation?locations=40.714728,-73.998672|40.758896,-73.985130"
```

### POST /elevation

Get elevation data using JSON payload:

```bash
curl -X POST "http://localhost:8000/elevation" \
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

- `AWS_ACCESS_KEY_ID`: AWS access key
- `AWS_SECRET_ACCESS_KEY`: AWS secret key  
- `AWS_DEFAULT_REGION`: AWS region (default: us-east-1)
- `CACHE_DIR`: Local cache directory (default: tile_cache)
- `BUCKET_NAME`: S3 bucket name (default: elevation-tiles-prod)

### S3 Bucket Structure

The service expects tiles in the following S3 structure:
```
s3://elevation-tiles-prod/geotiff/{z}/{x}/{y}.tif
```

Where:
- `{z}` is the zoom level
- `{x}` and `{y}` are tile coordinates in OpenStreetMap format

## Architecture

### Components

1. **FastAPI Application** (`app.py`): REST API endpoints
2. **Elevation Service** (`elevation_service.py`): Core logic for tile management and elevation extraction
3. **Tile Caching**: Local disk cache to minimize S3 requests
4. **S3 Integration**: Downloads tiles from S3 when not cached locally

### Tile System

- Uses OpenStreetMap tile numbering system
- Default zoom level: 10 (good balance between accuracy and tile size)
- Tiles are cached locally after first download
- Supports GeoTIFF format with rasterio

### Error Handling

- Returns elevation 0.0 for locations where data is unavailable
- Logs errors for debugging
- Graceful degradation when S3 is unavailable

## API Endpoints

- `GET /`: Service information
- `GET /elevation`: Get elevation data (Google API compatible)
- `POST /elevation`: Get elevation data via JSON
- `GET /health`: Health check endpoint

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest
```

### Building Docker Image

```bash
docker build -t elevation-service .
```

### Cache Management

The service provides methods to manage the tile cache:

- View cache statistics via the service logs
- Clear cache by deleting the `tile_cache` directory
- Cache persists between container restarts when using docker-compose

## Performance Considerations

- First request for a location will be slower (tile download)
- Subsequent requests for the same area are fast (cached)
- Consider pre-warming cache for frequently accessed areas
- Monitor disk space usage for the cache directory

## Troubleshooting

### Common Issues

1. **AWS Credentials**: Ensure AWS credentials are properly configured
2. **S3 Permissions**: Verify read access to the elevation tiles bucket
3. **Disk Space**: Monitor cache directory size
4. **Network**: Ensure connectivity to S3

### Logs

Check service logs for detailed error information:
```bash
docker-compose logs elevation-service
```

## License

MIT License
