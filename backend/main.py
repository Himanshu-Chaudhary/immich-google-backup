from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Query, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
from contextlib import asynccontextmanager
from loguru import logger
import logging
import httpx
import io

from database import get_database, init_database
from models import ProcessedPhoto
from schemas import (
    ScanResponse, UploadRequest, UploadResponse, 
    MarkProcessedRequest, GoogleAuthResponse,
    GoogleAuthCallbackRequest, StatsResponse,
    PhotoResponse, ImmichAsset
)
from services.immich_service import ImmichService
from services.google_photos_service import GooglePhotosService
from services.scheduler_service import SchedulerService
from config.logging import setup_logging

# Global scheduler instance
scheduler_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global scheduler_service
    
    # Setup logging
    setup_logging()
    logger.info("Starting Immich Google Photos Backup Service")
    
    # Initialize database
    init_database()
    logger.info("Database initialized")
    
    # Start scheduler
    scheduler_service = SchedulerService()
    scheduler_service.start()
    logger.info("Scheduler service started")
    
    yield
    
    # Cleanup
    if scheduler_service:
        scheduler_service.stop()
        logger.info("Scheduler service stopped")
    
    logger.info("Application shutdown complete")

# Initialize FastAPI app
app = FastAPI(
    title="Immich Google Photos Backup",
    description="A service to backup Immich photos to Google Photos",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database initialization is now handled in lifespan manager

# Initialize services
def get_immich_service():
    return ImmichService()

def get_google_photos_service(db: Session = Depends(get_database)):
    return GooglePhotosService(db)

@app.get("/")
async def root():
    return {"message": "Immich Google Photos Backup Service", "version": "1.0.0"}

@app.get("/debug/count")
async def debug_count():
    """Debug endpoint to test asset count"""
    try:
        immich_service = ImmichService()
        
        # Test direct API call for count
        import httpx
        async with httpx.AsyncClient() as client:
            url = f"{immich_service.api_url}/search/smart"
            headers = immich_service._get_headers()
            
            payload = {
                "query": "*",
                "size": 1,
            }
            
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            
            return {
                "direct_api_total": data.get("assets", {}).get("total", "not found"),
                "service_count": await immich_service.get_asset_count(),
                "api_url": url,
                "payload": payload,
                "status": "success"
            }
            
    except Exception as e:
        return {
            "error": str(e),
            "status": "error"
        }

@app.get("/debug/asset/{asset_id}")
async def debug_asset(asset_id: str):
    """Debug endpoint to test individual asset fetching"""
    try:
        immich_service = ImmichService()
        
        # Test direct API call
        import httpx
        async with httpx.AsyncClient() as client:
            url = f"{immich_service.api_url}/assets/{asset_id}"
            headers = immich_service._get_headers()
            
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            
            exif_info = data.get("exifInfo", {}) or {}
            file_size = exif_info.get("fileSizeInByte", 0)
            
            return {
                "asset_id": asset_id,
                "file_size": file_size,
                "has_exif": bool(exif_info),
                "exif_keys": list(exif_info.keys()) if exif_info else [],
                "api_url": url,
                "status": "success"
            }
            
    except Exception as e:
        return {
            "asset_id": asset_id,
            "error": str(e),
            "status": "error"
        }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        db = next(get_database())
        db.execute("SELECT 1")
        db.close()
        
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unhealthy")

@app.get("/thumbnail/{asset_id}")
async def proxy_thumbnail(asset_id: str):
    """Proxy thumbnail requests to Immich with authentication"""
    try:
        immich_service = ImmichService()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{immich_service.api_url}/assets/{asset_id}/thumbnail",
                headers={"X-API-Key": immich_service.api_key},
                params={"size": "thumbnail"}
            )
            response.raise_for_status()
            
            return StreamingResponse(
                io.BytesIO(response.content),
                media_type=response.headers.get("content-type", "image/webp"),
                headers={
                    "Cache-Control": "public, max-age=31536000",
                    "Content-Length": str(len(response.content))
                }
            )
    except Exception as e:
        logger.error(f"Error proxying thumbnail for {asset_id}: {e}")
        raise HTTPException(status_code=404, detail="Thumbnail not found")

@app.get("/test-service")
async def test_service(request: Request = None):
    """Test endpoint to verify Immich connection"""
    try:
        service = ImmichService()
        # Fetch a small number of assets to confirm connectivity
        assets = await service.get_all_assets(request=request)
        return {
            "status": "success",
            "message": f"Successfully connected to Immich and found {len(assets)} assets.",
            "api_url": service.api_url,
            "has_api_key": bool(service.api_key)
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__
        }

@app.post("/scan", response_model=ScanResponse)
async def scan_for_new_photos(
    request: Request,
    db: Session = Depends(get_database),
    skip: int = 0,
    take: int = 100
):
    """Scan Immich for new photos that haven't been uploaded to Google Photos yet."""
    try:
        immich_service = ImmichService()
        
        # Get a paginated list of assets from Immich
        paginated_assets = await immich_service.get_all_assets(request=request, skip=skip, take=take)
        
        # In a real-world scenario, you would still want to check against processed photos
        # For this implementation, we will just return the paginated assets
        
        return ScanResponse(
            total_found=await immich_service.get_asset_count(), # This is a placeholder
            new_photos=paginated_assets,
            already_processed=0, # This would be calculated in a full implementation
            filtered_by_size=0 # This would be calculated in a full implementation
        )
    except Exception as e:
        logger.error(f"Error scanning photos: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/assets/count")
async def get_asset_count():
    """Get the total number of assets in Immich."""
    try:
        immich_service = ImmichService()
        count = await immich_service.get_asset_count()
        return {"total": count}
    except Exception as e:
        logger.error(f"Error getting asset count: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/upload", response_model=UploadResponse)
async def upload_photos_to_google(
    request: UploadRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_database),
    immich_service: ImmichService = Depends(get_immich_service),
    google_service: GooglePhotosService = Depends(get_google_photos_service)
):
    """Upload selected photos to Google Photos"""
    
    if not google_service.is_authenticated():
        raise HTTPException(status_code=401, detail="Not authenticated with Google Photos")
    
    success_list = []
    failed_list = []
    
    for asset_id in request.asset_ids:
        try:
            # Get asset details from Immich
            asset = await immich_service.get_asset_by_id(asset_id)
            if not asset:
                failed_list.append({"asset_id": asset_id, "error": "Asset not found in Immich"})
                continue
            
            # Download asset data
            file_data = await immich_service.download_asset(asset_id)
            
            # Upload to Google Photos
            upload_result = await google_service.upload_media(
                file_data, asset.originalFileName, asset.type.lower()
            )
            
            if upload_result['success']:
                # Save to database
                processed_photo = ProcessedPhoto(
                    immich_asset_id=asset.id,
                    immich_filename=asset.originalFileName,
                    immich_filepath=asset.originalPath,
                    file_size_bytes=asset.fileSize,
                    file_type="photo" if asset.type.upper() == "IMAGE" else "video",
                    mime_type=asset.type.lower(),
                    is_uploaded_to_google=True,
                    is_marked_processed=True,
                    google_photos_id=upload_result['id'],
                    google_photos_url=upload_result['url'],
                    processed_at=datetime.utcnow(),
                    uploaded_at=datetime.utcnow()
                )
                db.add(processed_photo)
                db.commit()
                
                success_list.append(asset_id)
            else:
                failed_list.append({"asset_id": asset_id, "error": upload_result['error']})
                
        except Exception as e:
            failed_list.append({"asset_id": asset_id, "error": str(e)})
    
    return UploadResponse(success=success_list, failed=failed_list)

@app.post("/mark-processed")
async def mark_photos_as_processed(
    request: MarkProcessedRequest,
    db: Session = Depends(get_database),
    immich_service: ImmichService = Depends(get_immich_service)
):
    """Mark photos as processed without uploading to Google Photos"""
    success_count = 0
    
    for asset_id in request.asset_ids:
        try:
            # Check if already processed
            existing = db.query(ProcessedPhoto).filter(
                ProcessedPhoto.immich_asset_id == asset_id
            ).first()
            
            if existing:
                continue
            
            # Get asset details from Immich
            asset = await immich_service.get_asset_by_id(asset_id)
            if not asset:
                continue
            
            # Save to database as processed but not uploaded
            processed_photo = ProcessedPhoto(
                immich_asset_id=asset.id,
                immich_filename=asset.originalFileName,
                immich_filepath=asset.originalPath,
                file_size_bytes=asset.fileSize,
                file_type="photo" if asset.type.upper() == "IMAGE" else "video",
                mime_type=asset.type.lower(),
                is_uploaded_to_google=False,
                is_marked_processed=True,
                processed_at=datetime.utcnow()
            )
            db.add(processed_photo)
            success_count += 1
            
        except Exception as e:
            print(f"Error marking asset {asset_id} as processed: {e}")
    
    db.commit()
    return {"message": f"Marked {success_count} photos as processed"}

@app.get("/processed-photos", response_model=List[PhotoResponse])
async def get_processed_photos(
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_database)
):
    """Get list of processed photos"""
    photos = db.query(ProcessedPhoto).offset(offset).limit(limit).all()
    return photos

@app.get("/stats", response_model=StatsResponse)
async def get_stats(db: Session = Depends(get_database)):
    """Get processing statistics"""
    total_processed = db.query(ProcessedPhoto).count()
    uploaded_to_google = db.query(ProcessedPhoto).filter(
        ProcessedPhoto.is_uploaded_to_google == True
    ).count()
    marked_only = db.query(ProcessedPhoto).filter(
        ProcessedPhoto.is_marked_processed == True,
        ProcessedPhoto.is_uploaded_to_google == False
    ).count()
    
    return StatsResponse(
        total_processed=total_processed,
        uploaded_to_google=uploaded_to_google,
        marked_only=marked_only,
        pending=0  # This would require scanning Immich each time
    )

# Google Photos Authentication Endpoints
@app.get("/auth/google", response_model=GoogleAuthResponse)
async def get_google_auth_url(google_service: GooglePhotosService = Depends(get_google_photos_service)):
    """Get Google Photos authentication URL"""
    try:
        auth_url = google_service.get_auth_url()
        return GoogleAuthResponse(auth_url=auth_url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating auth URL: {str(e)}")

@app.post("/auth/google/callback")
async def handle_google_auth_callback(
    request: GoogleAuthCallbackRequest,
    google_service: GooglePhotosService = Depends(get_google_photos_service)
):
    """Handle Google Photos OAuth callback"""
    try:
        success = await google_service.handle_oauth_callback(request.code)
        if success:
            return {"message": "Authentication successful"}
        else:
            raise HTTPException(status_code=400, detail="Authentication failed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error handling callback: {str(e)}")

@app.get("/auth/google/status")
async def get_google_auth_status(google_service: GooglePhotosService = Depends(get_google_photos_service)):
    """Check Google Photos authentication status"""
    is_authenticated = google_service.is_authenticated()
    return {"authenticated": is_authenticated}

@app.delete("/auth/google")
async def revoke_google_auth(google_service: GooglePhotosService = Depends(get_google_photos_service)):
    """Revoke Google Photos authentication"""
    try:
        success = google_service.revoke_authentication()
        if success:
            return {"message": "Authentication revoked"}
        else:
            raise HTTPException(status_code=500, detail="Failed to revoke authentication")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error revoking authentication: {str(e)}")

# Job Management Endpoints
@app.get("/jobs/status")
async def get_job_status():
    """Get status of all scheduled jobs"""
    global scheduler_service
    if not scheduler_service:
        raise HTTPException(status_code=503, detail="Scheduler service not available")
    
    try:
        jobs = scheduler_service.get_job_status()
        return {
            "jobs": jobs,
            "auto_scan_enabled": scheduler_service.enable_auto_scan,
            "auto_upload_enabled": scheduler_service.enable_auto_upload,
            "scan_interval_hours": scheduler_service.auto_scan_interval
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting job status: {str(e)}")

@app.post("/jobs/{job_id}/pause")
async def pause_job(job_id: str):
    """Pause a scheduled job"""
    global scheduler_service
    if not scheduler_service:
        raise HTTPException(status_code=503, detail="Scheduler service not available")
    
    success = scheduler_service.pause_job(job_id)
    if success:
        return {"message": f"Job {job_id} paused"}
    else:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found or could not be paused")

@app.post("/jobs/{job_id}/resume")
async def resume_job(job_id: str):
    """Resume a scheduled job"""
    global scheduler_service
    if not scheduler_service:
        raise HTTPException(status_code=503, detail="Scheduler service not available")
    
    success = scheduler_service.resume_job(job_id)
    if success:
        return {"message": f"Job {job_id} resumed"}
    else:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found or could not be resumed")

@app.post("/jobs/run-scan")
async def trigger_manual_scan():
    """Manually trigger a scan job"""
    global scheduler_service
    if not scheduler_service:
        raise HTTPException(status_code=503, detail="Scheduler service not available")
    
    try:
        # Run the scan job manually
        await scheduler_service._auto_scan_job()
        return {"message": "Manual scan completed successfully"}
    except Exception as e:
        logger.error(f"Error in manual scan: {e}")
        raise HTTPException(status_code=500, detail=f"Error running manual scan: {str(e)}")

@app.post("/jobs/run-upload")
async def trigger_manual_upload():
    """Manually trigger an upload job"""
    global scheduler_service
    if not scheduler_service:
        raise HTTPException(status_code=503, detail="Scheduler service not available")
    
    try:
        # Run the upload job manually
        await scheduler_service._auto_upload_job()
        return {"message": "Manual upload completed successfully"}
    except Exception as e:
        logger.error(f"Error in manual upload: {e}")
        raise HTTPException(status_code=500, detail=f"Error running manual upload: {str(e)}")

@app.get("/logs")
async def get_recent_logs(lines: int = 100):
    """Get recent log entries"""
    log_file_path = os.getenv("LOG_FILE_PATH", "/app/data/logs/app.log")
    
    try:
        if not os.path.exists(log_file_path):
            return {"logs": [], "message": "Log file not found"}
        
        with open(log_file_path, 'r') as f:
            log_lines = f.readlines()
        
        # Get the last N lines
        recent_logs = log_lines[-lines:] if len(log_lines) > lines else log_lines
        
        return {
            "logs": [line.strip() for line in recent_logs],
            "total_lines": len(log_lines),
            "returned_lines": len(recent_logs)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading logs: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 