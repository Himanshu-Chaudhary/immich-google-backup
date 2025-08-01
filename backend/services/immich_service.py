import httpx
import os
from typing import List, Optional
from schemas import ImmichAsset

class ImmichService:
    def __init__(self):
        self.api_url = os.getenv("IMMICH_API_URL")
        self.api_key = os.getenv("IMMICH_API_KEY") 
        self.max_photo_size = int(os.getenv("MAX_PHOTO_SIZE_MB", "10")) * 1024 * 1024  # Convert MB to bytes
        self.max_video_size = int(os.getenv("MAX_VIDEO_SIZE_MB", "25")) * 1024 * 1024
        
        if not self.api_url or not self.api_key:
            raise ValueError("IMMICH_API_URL and IMMICH_API_KEY must be set")
    
    def _get_headers(self):
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
    
    async def get_all_assets(self, limit: int = 1000) -> List[ImmichAsset]:
        """Get all assets from Immich using the proven working approach"""
        async with httpx.AsyncClient() as client:
            try:
                # Use the exact working approach from our standalone test
                url = f"{self.api_url}/search/smart"
                headers = {
                    "X-API-Key": self.api_key,
                    "Content-Type": "application/json"
                }
                payload = {
                    "query": "*",
                    "size": limit
                }
                
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                
                data = response.json()
                assets_data = data.get("assets", {}).get("items", [])
                
                assets = []
                for asset_data in assets_data:
                    # Extract file size from exifInfo if available
                    exif_info = asset_data.get("exifInfo")
                    file_size = 0
                    if exif_info and isinstance(exif_info, dict):
                        file_size = exif_info.get("fileSizeInByte", 0)
                    
                    # Create asset using the exact same approach that works standalone
                    asset = ImmichAsset(
                        id=asset_data["id"],
                        originalFileName=asset_data.get("originalFileName", ""),
                        originalPath=asset_data.get("originalPath", ""),
                        type=asset_data.get("type", "IMAGE"),
                        fileCreatedAt=asset_data.get("fileCreatedAt", ""),
                        fileModifiedAt=asset_data.get("fileModifiedAt", ""),
                        fileSize=file_size,
                        exifInfo=exif_info
                    )
                    assets.append(asset)
                
                return assets
                
            except Exception as e:
                raise Exception(f"Error fetching assets from Immich: {str(e)}")
    
    async def get_asset_by_id(self, asset_id: str) -> Optional[ImmichAsset]:
        """Get a specific asset by ID"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.api_url}/assets/{asset_id}",
                    headers=self._get_headers()
                )
                response.raise_for_status()
                
                asset_data = response.json()
                return ImmichAsset(
                    id=asset_data["id"],
                    originalFileName=asset_data.get("originalFileName", ""),
                    originalPath=asset_data.get("originalPath", ""),
                    type=asset_data.get("type", "IMAGE"),
                    fileCreatedAt=asset_data.get("fileCreatedAt", ""),
                    fileModifiedAt=asset_data.get("fileModifiedAt", ""),
                    fileSize=asset_data.get("fileSize", 0),
                    exifInfo=asset_data.get("exifInfo")
                )
                
            except httpx.HTTPError as e:
                if e.response.status_code == 404:
                    return None
                raise Exception(f"Error fetching asset {asset_id} from Immich: {e}")
    
    async def download_asset(self, asset_id: str) -> bytes:
        """Download asset data from Immich"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.api_url}/assets/{asset_id}/original",
                    headers=self._get_headers()
                )
                response.raise_for_status()
                return response.content
                
            except httpx.HTTPError as e:
                raise Exception(f"Error downloading asset {asset_id} from Immich: {e}")
    
    def filter_assets_by_size(self, assets: List[ImmichAsset]) -> tuple[List[ImmichAsset], int]:
        """Filter assets by size limits and return filtered assets and count of filtered out"""
        filtered_assets = []
        filtered_count = 0
        
        for asset in assets:
            file_size = asset.fileSize
            asset_type = asset.type.upper()
            
            if asset_type == "IMAGE" and file_size <= self.max_photo_size:
                filtered_assets.append(asset)
            elif asset_type == "VIDEO" and file_size <= self.max_video_size:
                filtered_assets.append(asset)
            else:
                filtered_count += 1
        
        return filtered_assets, filtered_count 