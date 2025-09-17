import os
import math
import asyncio
import aiofiles
from pathlib import Path
from typing import Optional, Tuple
import boto3
import rasterio
import numpy as np
import logging
from botocore.exceptions import NoCredentialsError, ClientError

logger = logging.getLogger(__name__)

class ElevationService:
    def __init__(self, cache_dir: str = "tile_cache", bucket_name: str = "elevation-tiles-prod"):
        self.cache_dir = Path(cache_dir)
        self.bucket_name = bucket_name
        self.cache_dir.mkdir(exist_ok=True)
        
        # Initialize S3 client for anonymous access
        try:
            from botocore import UNSIGNED
            from botocore.config import Config
            self.s3_client = boto3.client(
                's3',
                config=Config(signature_version=UNSIGNED)
            )
            logger.info("S3 client initialized for anonymous access")
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {e}")
            raise

    def mercator(self, lat, lon):
        x1, y1 = lon * np.pi / 180, lat * np.pi / 180
        x, y = x1, np.log(np.tan(0.25 * np.pi + 0.5 * y1) + 1e-32)
        return x, y

    def _mercator_to_tilespace(self, xm, ym, zoom):
        tiles = 2**zoom
        diameter = 2 * np.pi
        x = int(tiles * (xm + np.pi) / diameter)
        y = int(tiles * (np.pi - ym) / diameter)
        return x, y

    def deg2num(self, lat_deg: float, lon_deg: float, zoom: int) -> Tuple[int, int]:
        """Convert lat/lon to tile numbers (OpenStreetMap format)"""
        xm, ym = self.mercator(lat_deg, lon_deg)
        x, y = self._mercator_to_tilespace(xm, ym, zoom)
        return x, y
    
    def get_tile_path(self, z: int, x: int, y: int) -> Path:
        """Get local cache path for tile"""
        return self.cache_dir / f"{z}" / f"{x}" / f"{y}.tif"
    
    def get_s3_key(self, z: int, x: int, y: int) -> str:
        """Get S3 key for tile"""
        return f"geotiff/{z}/{x}/{y}.tif"
    
    async def download_tile(self, z: int, x: int, y: int) -> Optional[Path]:
        """Download tile from S3 to local cache"""
        tile_path = self.get_tile_path(z, x, y)
        s3_key = self.get_s3_key(z, x, y)
        
        # Create directory if it doesn't exist
        tile_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # Download from S3
            logger.info(f"Downloading tile {z}/{x}/{y} from S3")
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=s3_key)
            
            # Write to local file
            async with aiofiles.open(tile_path, 'wb') as f:
                await f.write(response['Body'].read())
            
            logger.info(f"Successfully downloaded tile {z}/{x}/{y}")
            return tile_path
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'NoSuchKey':
                logger.warning(f"Tile {z}/{x}/{y} not found in S3")
            else:
                logger.error(f"Error downloading tile {z}/{x}/{y}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error downloading tile {z}/{x}/{y}: {e}")
            return None
    
    async def get_tile(self, z: int, x: int, y: int) -> Optional[Path]:
        """Get tile from cache or download from S3"""
        tile_path = self.get_tile_path(z, x, y)
        
        # Check if tile exists in cache
        if tile_path.exists():
            logger.debug(f"Using cached tile {z}/{x}/{y}")
            return tile_path
        
        # Download from S3
        return await self.download_tile(z, x, y)
    
    def extract_elevation(self, tile_path: Path, lat: float, lon: float) -> Optional[float]:
        """Extract elevation value from GeoTIFF tile at given coordinates"""
        try:
            with rasterio.open(tile_path) as dataset:
                # Transform coordinates from WGS84 to dataset CRS if needed
                from rasterio.warp import transform
                if dataset.crs != 'EPSG:4326':
                    x, y = transform('EPSG:4326', dataset.crs, [lon], [lat])
                    x, y = x[0], y[0]
                else:
                    x, y = lon, lat
                
                # Convert to pixel coordinates
                try:
                    row, col = dataset.index(x, y)
                except ValueError as e:
                    logger.debug(f"Coordinates ({lat}, {lon}) outside tile bounds: {e}")
                    return None
                
                # Check if coordinates are within the tile
                if (0 <= row < dataset.height and 0 <= col < dataset.width):
                    # Read the elevation value
                    elevation_array = dataset.read(1)
                    elevation = float(elevation_array[row, col])
                    
                    # Handle NoData values
                    if dataset.nodata is not None and elevation == dataset.nodata:
                        logger.debug(f"NoData value at coordinates ({lat}, {lon})")
                        return None
                    
                    logger.info(f"Extracted elevation {elevation}m at coordinates ({lat}, {lon})")
                    return elevation
                else:
                    logger.debug(f"Pixel coordinates ({row}, {col}) outside tile dimensions ({dataset.height}, {dataset.width})")
                    return None
                    
        except Exception as e:
            logger.error(f"Error extracting elevation from {tile_path}: {e}")
            return None
    
    async def get_elevation(self, lat: float, lon: float, zoom: int = 11) -> float:
        """Get elevation for given coordinates"""
        # Convert coordinates to tile numbers
        x, y = self.deg2num(lat, lon, zoom)
        
        # Get tile
        tile_path = await self.get_tile(zoom, x, y)
        if not tile_path:
            logger.warning(f"Could not get tile for coordinates ({lat}, {lon})")
            return 0.0
        
        # Extract elevation
        elevation = self.extract_elevation(tile_path, lat, lon)
        if elevation is None:
            logger.warning(f"Could not extract elevation for coordinates ({lat}, {lon})")
            return 0.0
        
        return elevation

