import httpx
import os
from typing import List, Optional
from schemas import ImmichAsset
from fastapi import Request

class ImmichService:
    def __init__(self):
        self.api_url = os.getenv('IMMICH_API_URL', 'http://immich:2283/api')
        self.api_key = os.getenv('IMMICH_API_KEY', '')
        self.max_photo_size = int(os.getenv('MAX_PHOTO_SIZE_MB', 200)) * 1024 * 1024
        self.max_video_size = int(os.getenv('MAX_VIDEO_SIZE_MB', 500)) * 1024 * 1024
        
        if not self.api_key:
            raise ValueError("IMMICH_API_KEY environment variable is required")
    
    def _get_headers(self) -> dict:
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
    
    async def get_all_assets(self, limit: int = 1000, request: Optional[Request] = None) -> List[ImmichAsset]:
        """Get all assets from Immich using pagination"""
        async with httpx.AsyncClient() as client:
            try:
                assets = []
                cursor = None
                
                # Determine the base URL for thumbnails based on the request
                if request:
                    # Use the same protocol and host as the request, with our backend port
                    base_url = f"{request.url.scheme}://{request.url.hostname}:{request.url.port or 8456}"
                else:
                    # Fallback for when called without request context
                    base_url = "http://localhost:8456"
                
                while True:
                    # Use smart search to get all assets
                    url = f"{self.api_url}/search/smart"
                    headers = self._get_headers()

                    payload = {
                        "query": "*",
                        "size": 1000,
                    }
                    if cursor:
                        payload["cursor"] = cursor

                    resp = await client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()

                    items = data.get("assets", {}).get("items", [])
                    for asset_data in items:
                        exif_info = asset_data.get("exifInfo", {}) or {}
                        file_size = (
                            asset_data.get("fileSizeInByte")
                            or exif_info.get("fileSizeInByte")
                            or asset_data.get("fileSize")
                            or 0
                        )

                        asset_id = asset_data["id"]

                        assets.append(
                            ImmichAsset(
                                id=asset_id,
                                originalFileName=asset_data.get("originalFileName", ""),
                                originalPath=asset_data.get("originalPath", ""),
                                type=asset_data.get("type", "IMAGE"),
                                fileCreatedAt=asset_data.get("fileCreatedAt", ""),
                                fileModifiedAt=asset_data.get("fileModifiedAt", ""),
                                fileSize=file_size,
                                thumbnailUrl=f"{base_url}/thumbnail/{asset_id}",
                                originalUrl=f"{self.api_url}/assets/{asset_id}/original",
                                exifInfo=exif_info,
                            )
                        )

                    # pagination
                    cursor = data.get("assets", {}).get("cursor")
                    if not cursor:
                        break

                return assets

            except Exception as e:
                raise Exception(f"Error fetching assets from Immich: {str(e)}")
    
    async def enrich_asset_details(self, asset: ImmichAsset) -> ImmichAsset:
        """Enrich asset with full details from individual asset endpoint"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.api_url}/assets/{asset.id}",
                    headers=self._get_headers()
                )
                response.raise_for_status()
                
                data = response.json()
                # Update file size from the detailed response
                if 'exifInfo' in data and 'fileSizeInByte' in data['exifInfo']:
                    asset.fileSize = data['exifInfo']['fileSizeInByte']
                
                return asset
            except Exception:
                # If enrichment fails, return original asset
                return asset
    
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