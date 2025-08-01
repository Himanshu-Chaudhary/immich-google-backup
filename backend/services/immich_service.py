import httpx
import os
from typing import List, Optional
from schemas import ImmichAsset
from fastapi import Request
import logging

logger = logging.getLogger(__name__)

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
    
    async def get_all_assets(self, request: Optional[Request] = None, skip: int = 0, take: int = 100) -> List[ImmichAsset]:
        """Fetch a paginated list of assets from Immich."""
        
        # Determine base URL for thumbnails from request context
        if request:
            base_url = f"{request.url.scheme}://{request.url.hostname}:{request.url.port or 8456}"
        else:
            base_url = "http://localhost:8456"

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Immich search/smart returns max 1000 items per page
                # We need to calculate which Immich page(s) to fetch based on our skip/take
                immich_page_size = 1000
                start_immich_page = (skip // immich_page_size) + 1
                items_to_skip_in_first_page = skip % immich_page_size
                
                assets = []
                items_collected = 0
                current_immich_page = start_immich_page
                
                logger.info(f"Fetching assets: skip={skip}, take={take}")
                logger.info(f"Starting from Immich page {start_immich_page}, skipping {items_to_skip_in_first_page} items in first page")
                
                while items_collected < take:
                    # Fetch current Immich page
                    url = f"{self.api_url}/search/smart"
                    headers = self._get_headers()
                    
                    payload = {
                        "query": "*",  # Wildcard query returns all assets
                        "size": immich_page_size,
                        "page": str(current_immich_page)
                    }
                    
                    resp = await client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    search_result = resp.json()
                    
                    assets_data = search_result.get("assets", {}).get("items", [])
                    
                    if not assets_data:
                        # No more assets available
                        break
                    
                    # Apply skip logic for the first page only
                    if current_immich_page == start_immich_page:
                        assets_data = assets_data[items_to_skip_in_first_page:]
                    
                    # Take only what we need
                    remaining_needed = take - items_collected
                    assets_data = assets_data[:remaining_needed]
                    
                    logger.info(f"Page {current_immich_page}: got {len(assets_data)} items after filtering")
                    
                    # Process each asset
                    for asset_data in assets_data:
                        asset_id = asset_data["id"]
                        
                        # Initialize with fallback values
                        file_size = 0
                        exif_info = {}
                        
                        # Get detailed asset info to get file size  
                        try:
                            async with httpx.AsyncClient() as detail_client:
                                detail_url = f"{self.api_url}/assets/{asset_id}"
                                detail_resp = await detail_client.get(detail_url, headers=self._get_headers())
                                detail_resp.raise_for_status()
                                detailed_data = detail_resp.json()
                                
                                exif_info = detailed_data.get("exifInfo", {}) or {}
                                file_size = exif_info.get("fileSizeInByte", 0)
                                
                        except Exception as e:
                            logger.error(f"Failed to get detailed asset info for {asset_id}: {e}")
                            # Use fallback values
                            exif_info = asset_data.get("exifInfo", {}) or {}
                            file_size = 0
                            
                        # If still 0, use estimates based on type
                        if file_size == 0:
                            if asset_data.get("type") == "VIDEO":
                                file_size = 25000000  # 25MB estimate for videos
                            else:
                                file_size = 3000000   # 3MB estimate for images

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
                        items_collected += 1
                    
                    current_immich_page += 1
                    
                    # Safety limit
                    if current_immich_page > 10:
                        logger.warning("Reached maximum page limit while fetching assets")
                        break
                
                logger.info(f"Returning {len(assets)} assets")
                return assets
                
            except httpx.RequestError as e:
                logger.error(f"Error fetching assets from Immich: {e}")
                raise Exception(f"Error fetching assets from Immich: {e}")

    async def get_asset_count(self) -> int:
        """Get the total number of assets in Immich by checking all pages."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                total_count = 0
                page = 1
                
                while True:
                    url = f"{self.api_url}/search/smart"
                    headers = self._get_headers()
                    
                    payload = {
                        "query": "*",
                        "size": 1000,
                        "page": str(page)
                    }
                    
                    resp = await client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    search_result = resp.json()
                    
                    items_in_page = len(search_result.get("assets", {}).get("items", []))
                    
                    if items_in_page == 0:
                        break
                        
                    total_count += items_in_page
                    page += 1
                    
                    # Safety limit to prevent infinite loops
                    if page > 10:
                        logger.warning("Reached maximum page limit (10) while counting assets")
                        break
                
                logger.info(f"Total assets discovered across {page-1} pages: {total_count}")
                return total_count
                
            except httpx.RequestError as e:
                logger.error(f"Error getting asset count from Immich: {e}")
                return 0
    
    async def get_asset_by_id(self, asset_id: str) -> Optional[ImmichAsset]:
        """Get a specific asset by ID and return a fully formed ImmichAsset"""
        async with httpx.AsyncClient() as client:
            try:
                url = f"{self.api_url}/assets/{asset_id}"
                headers = self._get_headers()
                resp = await client.get(url, headers=headers)
                resp.raise_for_status()
                
                asset_data = resp.json()
                exif_info = asset_data.get("exifInfo", {}) or {}
                file_size = exif_info.get("fileSizeInByte", 0)
                
                # We need the request context to build the thumbnail URL but it's not available here.
                # For now, we'll hardcode the localhost URL. This is a limitation to be addressed.
                base_url = "http://localhost:8456"

                return ImmichAsset(
                    id=asset_data["id"],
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
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    return None
                raise
            except Exception as e:
                logger.error(f"Error fetching asset {asset_id}: {e}")
                return None
    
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