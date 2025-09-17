from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import logging
from elevation_service import ElevationService

# Configure logging
import os
log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Elevation Service API",
    description="A microservice for retrieving elevation data from GeoTIFF tiles",
    version="1.0.0"
)

# Initialize elevation service
cache_dir = os.getenv('CACHE_DIR', 'tile_cache')
bucket_name = os.getenv('BUCKET_NAME', 'elevation-tiles-prod')

elevation_service = ElevationService(
    cache_dir=cache_dir,
    bucket_name=bucket_name
)

class LocationRequest(BaseModel):
    locations: List[dict]

class ElevationResult(BaseModel):
    elevation: float
    location: dict
    resolution: Optional[float] = None

class ElevationResponse(BaseModel):
    results: List[ElevationResult]
    status: str

@app.get("/")
async def root():
    return {"message": "Elevation Service API", "version": "1.0.0"}

@app.get("/elevation")
async def get_elevation(
    locations: str = Query(..., description="Pipe-separated lat,lng pairs (e.g., '40.714728,-73.998672|40.758896,-73.985130')"),
    key: Optional[str] = Query(None, description="API key (optional for compatibility)")
):
    """
    Get elevation data for specified locations.
    Compatible with Google Elevation API format.
    """
    try:
        # Parse locations string
        location_pairs = locations.split('|')
        parsed_locations = []
        
        for pair in location_pairs:
            try:
                lat_str, lng_str = pair.split(',')
                lat, lng = float(lat_str), float(lng_str)
                parsed_locations.append({"lat": lat, "lng": lng})
            except ValueError:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Invalid location format: {pair}. Expected format: lat,lng"
                )
        
        # Get elevation data
        results = []
        for location in parsed_locations:
            try:
                elevation = await elevation_service.get_elevation(location["lat"], location["lng"])
                results.append(ElevationResult(
                    elevation=elevation,
                    location=location,
                    resolution=30.0  # Approximate resolution for most elevation tiles
                ))
            except Exception as e:
                logger.error(f"Error getting elevation for {location}: {e}")
                results.append(ElevationResult(
                    elevation=0.0,
                    location=location,
                    resolution=None
                ))
        
        return ElevationResponse(results=results, status="OK")
        
    except Exception as e:
        logger.error(f"Error in get_elevation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/elevation")
async def post_elevation(request: LocationRequest):
    """
    Get elevation data for specified locations via POST request.
    """
    try:
        results = []
        for location in request.locations:
            try:
                lat = location.get("lat")
                lng = location.get("lng")
                
                if lat is None or lng is None:
                    raise ValueError("Location must have 'lat' and 'lng' fields")
                
                elevation = await elevation_service.get_elevation(float(lat), float(lng))
                results.append(ElevationResult(
                    elevation=elevation,
                    location={"lat": lat, "lng": lng},
                    resolution=30.0
                ))
            except Exception as e:
                logger.error(f"Error getting elevation for {location}: {e}")
                results.append(ElevationResult(
                    elevation=0.0,
                    location=location,
                    resolution=None
                ))
        
        return ElevationResponse(results=results, status="OK")
        
    except Exception as e:
        logger.error(f"Error in post_elevation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "elevation-service"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
