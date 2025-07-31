import os
import asyncio
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import sessionmaker
from loguru import logger

from database import engine
from models import ProcessedPhoto
from services.immich_service import ImmichService
from services.google_photos_service import GooglePhotosService

class SchedulerService:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.session_factory = sessionmaker(bind=engine)
        
        # Configuration from environment
        self.enable_auto_scan = os.getenv("ENABLE_AUTO_SCAN", "false").lower() == "true"
        self.auto_scan_interval = int(os.getenv("AUTO_SCAN_INTERVAL_HOURS", "24"))
        self.enable_auto_upload = os.getenv("ENABLE_AUTO_UPLOAD", "false").lower() == "true"
        self.auto_upload_batch_size = int(os.getenv("AUTO_UPLOAD_BATCH_SIZE", "50"))
        
        self._setup_jobs()
    
    def _setup_jobs(self):
        """Setup scheduled jobs based on configuration"""
        if self.enable_auto_scan:
            logger.info(f"Setting up auto-scan job every {self.auto_scan_interval} hours")
            self.scheduler.add_job(
                self._auto_scan_job,
                trigger=IntervalTrigger(hours=self.auto_scan_interval),
                id="auto_scan",
                name="Automatic Photo Scan",
                replace_existing=True
            )
        
        if self.enable_auto_upload:
            logger.info(f"Setting up auto-upload job every {self.auto_scan_interval} hours")
            self.scheduler.add_job(
                self._auto_upload_job,
                trigger=IntervalTrigger(hours=self.auto_scan_interval),
                id="auto_upload",
                name="Automatic Photo Upload",
                replace_existing=True
            )
    
    async def _auto_scan_job(self):
        """Automatic scan job - identifies new photos and adds them to database"""
        logger.info("Starting automatic scan job")
        
        try:
            immich_service = ImmichService()
            db = self.session_factory()
            
            # Get all assets from Immich
            all_assets = await immich_service.get_all_assets()
            logger.info(f"Found {len(all_assets)} total assets in Immich")
            
            # Filter by size limits
            filtered_assets, filtered_count = immich_service.filter_assets_by_size(all_assets)
            logger.info(f"Filtered out {filtered_count} assets by size limits")
            
            # Get already processed asset IDs
            processed_ids = db.query(ProcessedPhoto.immich_asset_id).all()
            processed_ids_set = {row[0] for row in processed_ids}
            
            # Find new assets
            new_assets = [asset for asset in filtered_assets if asset.id not in processed_ids_set]
            logger.info(f"Found {len(new_assets)} new assets to process")
            
            # Add new assets to database as pending
            new_count = 0
            for asset in new_assets:
                try:
                    processed_photo = ProcessedPhoto(
                        immich_asset_id=asset.id,
                        immich_filename=asset.originalFileName,
                        immich_filepath=asset.originalPath,
                        file_size_bytes=asset.fileSize,
                        file_type="photo" if asset.type.upper() == "IMAGE" else "video",
                        mime_type=asset.type.lower(),
                        is_uploaded_to_google=False,
                        is_marked_processed=False
                    )
                    db.add(processed_photo)
                    new_count += 1
                except Exception as e:
                    logger.error(f"Error adding asset {asset.id} to database: {e}")
            
            db.commit()
            db.close()
            
            logger.info(f"Auto-scan completed: Added {new_count} new photos to database")
            
        except Exception as e:
            logger.error(f"Error in auto-scan job: {e}")
    
    async def _auto_upload_job(self):
        """Automatic upload job - uploads pending photos to Google Photos"""
        if not self.enable_auto_upload:
            return
            
        logger.info("Starting automatic upload job")
        
        try:
            db = self.session_factory()
            google_service = GooglePhotosService(db)
            immich_service = ImmichService()
            
            # Check if authenticated with Google Photos
            if not google_service.is_authenticated():
                logger.warning("Auto-upload skipped: Not authenticated with Google Photos")
                db.close()
                return
            
            # Get pending photos (not uploaded and not marked as processed)
            pending_photos = db.query(ProcessedPhoto).filter(
                ProcessedPhoto.is_uploaded_to_google == False,
                ProcessedPhoto.is_marked_processed == False
            ).limit(self.auto_upload_batch_size).all()
            
            if not pending_photos:
                logger.info("No pending photos to upload")
                db.close()
                return
            
            logger.info(f"Found {len(pending_photos)} pending photos to upload")
            
            success_count = 0
            error_count = 0
            
            for photo in pending_photos:
                try:
                    # Download asset data from Immich
                    file_data = await immich_service.download_asset(photo.immich_asset_id)
                    
                    # Upload to Google Photos
                    upload_result = await google_service.upload_media(
                        file_data, photo.immich_filename, photo.mime_type
                    )
                    
                    if upload_result['success']:
                        # Update database record
                        photo.is_uploaded_to_google = True
                        photo.is_marked_processed = True
                        photo.google_photos_id = upload_result['id']
                        photo.google_photos_url = upload_result['url']
                        photo.processed_at = datetime.utcnow()
                        photo.uploaded_at = datetime.utcnow()
                        success_count += 1
                        
                        logger.info(f"Successfully uploaded: {photo.immich_filename}")
                    else:
                        photo.upload_error = upload_result['error']
                        error_count += 1
                        logger.error(f"Failed to upload {photo.immich_filename}: {upload_result['error']}")
                
                except Exception as e:
                    photo.upload_error = str(e)
                    error_count += 1
                    logger.error(f"Error uploading {photo.immich_filename}: {e}")
            
            db.commit()
            db.close()
            
            logger.info(f"Auto-upload completed: {success_count} successful, {error_count} failed")
            
        except Exception as e:
            logger.error(f"Error in auto-upload job: {e}")
    
    def start(self):
        """Start the scheduler"""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")
    
    def get_job_status(self):
        """Get status of all scheduled jobs"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger)
            })
        return jobs
    
    def pause_job(self, job_id: str):
        """Pause a specific job"""
        try:
            self.scheduler.pause_job(job_id)
            logger.info(f"Paused job: {job_id}")
            return True
        except Exception as e:
            logger.error(f"Error pausing job {job_id}: {e}")
            return False
    
    def resume_job(self, job_id: str):
        """Resume a specific job"""
        try:
            self.scheduler.resume_job(job_id)
            logger.info(f"Resumed job: {job_id}")
            return True
        except Exception as e:
            logger.error(f"Error resuming job {job_id}: {e}")
            return False 