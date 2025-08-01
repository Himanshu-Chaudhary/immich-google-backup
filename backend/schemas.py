from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class PhotoBase(BaseModel):
    immich_asset_id: str
    immich_filename: str
    immich_filepath: str
    file_size_bytes: int
    file_type: str
    mime_type: str
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[float] = None

class PhotoCreate(PhotoBase):
    pass

class PhotoResponse(PhotoBase):
    id: int
    is_uploaded_to_google: bool
    is_marked_processed: bool
    upload_error: Optional[str] = None
    google_photos_id: Optional[str] = None
    google_photos_url: Optional[str] = None
    created_at: datetime
    processed_at: Optional[datetime] = None
    uploaded_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class ImmichAsset(BaseModel):
    id: str
    originalFileName: str
    originalPath: str
    type: str  # 'IMAGE' or 'VIDEO'
    fileCreatedAt: str
    fileModifiedAt: str
    fileSize: int
    thumbnailUrl: str
    originalUrl: str
    exifInfo: Optional[dict] = None

class ScanResponse(BaseModel):
    total_found: int
    new_photos: List[ImmichAsset]
    already_processed: int
    filtered_by_size: int

class UploadRequest(BaseModel):
    asset_ids: List[str]

class UploadResponse(BaseModel):
    success: List[str]
    failed: List[dict]  # [{"asset_id": str, "error": str}]

class MarkProcessedRequest(BaseModel):
    asset_ids: List[str]

class GoogleAuthResponse(BaseModel):
    auth_url: str

class GoogleAuthCallbackRequest(BaseModel):
    code: str

class StatsResponse(BaseModel):
    total_processed: int
    uploaded_to_google: int
    marked_only: int
    pending: int 