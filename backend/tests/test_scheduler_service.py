import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta
from services.scheduler_service import SchedulerService
from models import ProcessedPhoto


class TestSchedulerService:
    """Test SchedulerService functionality"""
    
    def test_init_service_auto_scan_disabled(self):
        """Test SchedulerService initialization with auto-scan disabled"""
        with patch.dict('os.environ', {
            'ENABLE_AUTO_SCAN': 'false',
            'ENABLE_AUTO_UPLOAD': 'false'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'):
                service = SchedulerService()
                
                assert service.enable_auto_scan is False
                assert service.enable_auto_upload is False
                assert service.auto_scan_interval == 24
                assert service.auto_upload_batch_size == 50
    
    def test_init_service_auto_scan_enabled(self):
        """Test SchedulerService initialization with auto-scan enabled"""
        with patch.dict('os.environ', {
            'ENABLE_AUTO_SCAN': 'true',
            'AUTO_SCAN_INTERVAL_HOURS': '12',
            'ENABLE_AUTO_UPLOAD': 'true',
            'AUTO_UPLOAD_BATCH_SIZE': '25'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'):
                service = SchedulerService()
                
                assert service.enable_auto_scan is True
                assert service.enable_auto_upload is True
                assert service.auto_scan_interval == 12
                assert service.auto_upload_batch_size == 25
    
    def test_setup_jobs_with_auto_scan(self):
        """Test job setup with auto-scan enabled"""
        with patch.dict('os.environ', {
            'ENABLE_AUTO_SCAN': 'true',
            'AUTO_SCAN_INTERVAL_HOURS': '6'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'):
                
                mock_scheduler = Mock()
                with patch('services.scheduler_service.AsyncIOScheduler', return_value=mock_scheduler):
                    service = SchedulerService()
                    
                    # Check that job was added
                    mock_scheduler.add_job.assert_called()
                    call_args = mock_scheduler.add_job.call_args
                    assert 'auto_scan' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_auto_scan_job_success(self, db_session):
        """Test successful auto-scan job execution"""
        # Mock ImmichService
        mock_asset = Mock()
        mock_asset.id = "new-asset-123"
        mock_asset.originalFileName = "new-photo.jpg"
        mock_asset.originalPath = "/photos/new-photo.jpg" 
        mock_asset.fileSize = 5000000
        mock_asset.type = "IMAGE"
        
        mock_immich_service = Mock()
        mock_immich_service.get_all_assets = AsyncMock(return_value=[mock_asset])
        mock_immich_service.filter_assets_by_size = Mock(return_value=([mock_asset], 0))
        
        # Mock session factory
        mock_session_factory = Mock(return_value=db_session)
        
        with patch.dict('os.environ', {
            'ENABLE_AUTO_SCAN': 'true'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'), \
                 patch('services.scheduler_service.ImmichService', return_value=mock_immich_service):
                
                service = SchedulerService()
                service.session_factory = mock_session_factory
                
                # Run the auto-scan job
                await service._auto_scan_job()
                
                # Check that asset was added to database
                photo = db_session.query(ProcessedPhoto).filter(
                    ProcessedPhoto.immich_asset_id == "new-asset-123"
                ).first()
                
                assert photo is not None
                assert photo.immich_filename == "new-photo.jpg"
                assert photo.is_uploaded_to_google is False
                assert photo.is_marked_processed is False
    
    @pytest.mark.asyncio
    async def test_auto_scan_job_with_existing_photos(self, db_session, sample_processed_photo):
        """Test auto-scan job skipping existing photos"""
        # Mock asset that already exists
        mock_asset = Mock()
        mock_asset.id = sample_processed_photo.immich_asset_id
        mock_asset.originalFileName = sample_processed_photo.immich_filename
        mock_asset.originalPath = sample_processed_photo.immich_filepath
        mock_asset.fileSize = sample_processed_photo.file_size_bytes
        mock_asset.type = "IMAGE"
        
        mock_immich_service = Mock()
        mock_immich_service.get_all_assets = AsyncMock(return_value=[mock_asset])
        mock_immich_service.filter_assets_by_size = Mock(return_value=([mock_asset], 0))
        
        mock_session_factory = Mock(return_value=db_session)
        
        with patch.dict('os.environ', {
            'ENABLE_AUTO_SCAN': 'true'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'), \
                 patch('services.scheduler_service.ImmichService', return_value=mock_immich_service):
                
                service = SchedulerService()
                service.session_factory = mock_session_factory
                
                initial_count = db_session.query(ProcessedPhoto).count()
                await service._auto_scan_job()
                final_count = db_session.query(ProcessedPhoto).count()
                
                # Should not add duplicate
                assert final_count == initial_count
    
    @pytest.mark.asyncio
    async def test_auto_scan_job_error_handling(self, db_session):
        """Test error handling in auto-scan job"""
        mock_immich_service = Mock()
        mock_immich_service.get_all_assets = AsyncMock(side_effect=Exception("Immich connection failed"))
        
        mock_session_factory = Mock(return_value=db_session)
        
        with patch.dict('os.environ', {
            'ENABLE_AUTO_SCAN': 'true'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'), \
                 patch('services.scheduler_service.ImmichService', return_value=mock_immich_service), \
                 patch('loguru.logger') as mock_logger:
                
                service = SchedulerService()
                service.session_factory = mock_session_factory
                
                # Should not raise exception
                await service._auto_scan_job()
                
                # Should log error
                mock_logger.error.assert_called()
    
    @pytest.mark.asyncio
    async def test_auto_upload_job_success(self, db_session):
        """Test successful auto-upload job execution"""
        # Create pending photo
        pending_photo = ProcessedPhoto(
            immich_asset_id="pending-123",
            immich_filename="pending.jpg",
            immich_filepath="/photos/pending.jpg",
            file_size_bytes=3000000,
            file_type="photo",
            mime_type="image/jpeg",
            is_uploaded_to_google=False,
            is_marked_processed=False
        )
        db_session.add(pending_photo)
        db_session.commit()
        
        # Mock services
        mock_google_service = Mock()
        mock_google_service.is_authenticated.return_value = True
        mock_google_service.upload_media = AsyncMock(return_value={
            'success': True,
            'id': 'google-123',
            'url': 'https://photos.google.com/123'
        })
        
        mock_immich_service = Mock()
        mock_immich_service.download_asset = AsyncMock(return_value=b"fake image data")
        
        mock_session_factory = Mock(return_value=db_session)
        
        with patch.dict('os.environ', {
            'ENABLE_AUTO_UPLOAD': 'true',
            'AUTO_UPLOAD_BATCH_SIZE': '10'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'), \
                 patch('services.scheduler_service.GooglePhotosService', return_value=mock_google_service), \
                 patch('services.scheduler_service.ImmichService', return_value=mock_immich_service):
                
                service = SchedulerService()
                service.session_factory = mock_session_factory
                service.enable_auto_upload = True
                
                await service._auto_upload_job()
                
                # Check photo was updated
                db_session.refresh(pending_photo)
                assert pending_photo.is_uploaded_to_google is True
                assert pending_photo.is_marked_processed is True
                assert pending_photo.google_photos_id == 'google-123'
    
    @pytest.mark.asyncio
    async def test_auto_upload_job_not_authenticated(self, db_session):
        """Test auto-upload job when not authenticated"""
        mock_google_service = Mock()
        mock_google_service.is_authenticated.return_value = False
        
        mock_session_factory = Mock(return_value=db_session)
        
        with patch.dict('os.environ', {
            'ENABLE_AUTO_UPLOAD': 'true'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'), \
                 patch('services.scheduler_service.GooglePhotosService', return_value=mock_google_service), \
                 patch('loguru.logger') as mock_logger:
                
                service = SchedulerService()
                service.session_factory = mock_session_factory
                service.enable_auto_upload = True
                
                await service._auto_upload_job()
                
                # Should log warning and return early
                mock_logger.warning.assert_called_with("Auto-upload skipped: Not authenticated with Google Photos")
    
    @pytest.mark.asyncio
    async def test_auto_upload_job_no_pending_photos(self, db_session):
        """Test auto-upload job with no pending photos"""
        mock_google_service = Mock()
        mock_google_service.is_authenticated.return_value = True
        
        mock_session_factory = Mock(return_value=db_session)
        
        with patch.dict('os.environ', {
            'ENABLE_AUTO_UPLOAD': 'true'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'), \
                 patch('services.scheduler_service.GooglePhotosService', return_value=mock_google_service), \
                 patch('loguru.logger') as mock_logger:
                
                service = SchedulerService()
                service.session_factory = mock_session_factory
                service.enable_auto_upload = True
                
                await service._auto_upload_job()
                
                # Should log info and return
                mock_logger.info.assert_any_call("No pending photos to upload")
    
    @pytest.mark.asyncio
    async def test_auto_upload_job_upload_failure(self, db_session):
        """Test auto-upload job with upload failure"""
        # Create pending photo
        pending_photo = ProcessedPhoto(
            immich_asset_id="fail-upload-123",
            immich_filename="fail.jpg",
            immich_filepath="/photos/fail.jpg",
            file_size_bytes=2000000,
            file_type="photo",
            mime_type="image/jpeg",
            is_uploaded_to_google=False,
            is_marked_processed=False
        )
        db_session.add(pending_photo)
        db_session.commit()
        
        # Mock failed upload
        mock_google_service = Mock()
        mock_google_service.is_authenticated.return_value = True
        mock_google_service.upload_media = AsyncMock(return_value={
            'success': False,
            'error': 'Upload quota exceeded'
        })
        
        mock_immich_service = Mock()
        mock_immich_service.download_asset = AsyncMock(return_value=b"fake image data")
        
        mock_session_factory = Mock(return_value=db_session)
        
        with patch.dict('os.environ', {
            'ENABLE_AUTO_UPLOAD': 'true'
        }):
            with patch('services.scheduler_service.sessionmaker'), \
                 patch('services.scheduler_service.engine'), \
                 patch('services.scheduler_service.GooglePhotosService', return_value=mock_google_service), \
                 patch('services.scheduler_service.ImmichService', return_value=mock_immich_service):
                
                service = SchedulerService()
                service.session_factory = mock_session_factory
                service.enable_auto_upload = True
                
                await service._auto_upload_job()
                
                # Check error was recorded
                db_session.refresh(pending_photo)
                assert pending_photo.upload_error == 'Upload quota exceeded'
                assert pending_photo.is_uploaded_to_google is False
    
    def test_start_scheduler(self):
        """Test starting the scheduler"""
        with patch('services.scheduler_service.sessionmaker'), \
             patch('services.scheduler_service.engine'):
            
            mock_scheduler = Mock()
            mock_scheduler.running = False
            
            with patch('services.scheduler_service.AsyncIOScheduler', return_value=mock_scheduler):
                service = SchedulerService()
                service.start()
                
                mock_scheduler.start.assert_called_once()
    
    def test_stop_scheduler(self):
        """Test stopping the scheduler"""
        with patch('services.scheduler_service.sessionmaker'), \
             patch('services.scheduler_service.engine'):
            
            mock_scheduler = Mock()
            mock_scheduler.running = True
            
            with patch('services.scheduler_service.AsyncIOScheduler', return_value=mock_scheduler):
                service = SchedulerService()
                service.stop()
                
                mock_scheduler.shutdown.assert_called_once()
    
    def test_get_job_status(self):
        """Test getting job status"""
        with patch('services.scheduler_service.sessionmaker'), \
             patch('services.scheduler_service.engine'):
            
            mock_job = Mock()
            mock_job.id = "test-job"
            mock_job.name = "Test Job"
            mock_job.next_run_time = datetime.utcnow()
            mock_job.trigger = "interval"
            
            mock_scheduler = Mock()
            mock_scheduler.get_jobs.return_value = [mock_job]
            
            with patch('services.scheduler_service.AsyncIOScheduler', return_value=mock_scheduler):
                service = SchedulerService()
                jobs = service.get_job_status()
                
                assert len(jobs) == 1
                assert jobs[0]['id'] == "test-job"
                assert jobs[0]['name'] == "Test Job"
                assert jobs[0]['next_run'] is not None
    
    def test_pause_job_success(self):
        """Test successfully pausing a job"""
        with patch('services.scheduler_service.sessionmaker'), \
             patch('services.scheduler_service.engine'):
            
            mock_scheduler = Mock()
            mock_scheduler.pause_job.return_value = None
            
            with patch('services.scheduler_service.AsyncIOScheduler', return_value=mock_scheduler):
                service = SchedulerService()
                result = service.pause_job("test-job")
                
                assert result is True
                mock_scheduler.pause_job.assert_called_with("test-job")
    
    def test_pause_job_error(self):
        """Test pausing job with error"""
        with patch('services.scheduler_service.sessionmaker'), \
             patch('services.scheduler_service.engine'):
            
            mock_scheduler = Mock()
            mock_scheduler.pause_job.side_effect = Exception("Job not found")
            
            with patch('services.scheduler_service.AsyncIOScheduler', return_value=mock_scheduler), \
                 patch('loguru.logger'):
                service = SchedulerService()
                result = service.pause_job("nonexistent-job")
                
                assert result is False
    
    def test_resume_job_success(self):
        """Test successfully resuming a job"""
        with patch('services.scheduler_service.sessionmaker'), \
             patch('services.scheduler_service.engine'):
            
            mock_scheduler = Mock()
            mock_scheduler.resume_job.return_value = None
            
            with patch('services.scheduler_service.AsyncIOScheduler', return_value=mock_scheduler):
                service = SchedulerService()
                result = service.resume_job("test-job")
                
                assert result is True
                mock_scheduler.resume_job.assert_called_with("test-job")
    
    def test_resume_job_error(self):
        """Test resuming job with error"""
        with patch('services.scheduler_service.sessionmaker'), \
             patch('services.scheduler_service.engine'):
            
            mock_scheduler = Mock()
            mock_scheduler.resume_job.side_effect = Exception("Job not found")
            
            with patch('services.scheduler_service.AsyncIOScheduler', return_value=mock_scheduler), \
                 patch('loguru.logger'):
                service = SchedulerService()
                result = service.resume_job("nonexistent-job")
                
                assert result is False 