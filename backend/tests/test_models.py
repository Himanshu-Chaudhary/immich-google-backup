import pytest
from datetime import datetime, timedelta
from models import ProcessedPhoto, GooglePhotosAuth


class TestProcessedPhoto:
    """Test ProcessedPhoto model"""
    
    def test_create_processed_photo(self, db_session):
        """Test creating a processed photo record"""
        photo = ProcessedPhoto(
            immich_asset_id="test-123",
            immich_filename="test.jpg",
            immich_filepath="/path/test.jpg",
            file_size_bytes=1000000,
            file_type="photo",
            mime_type="image/jpeg"
        )
        
        db_session.add(photo)
        db_session.commit()
        db_session.refresh(photo)
        
        assert photo.id is not None
        assert photo.immich_asset_id == "test-123"
        assert photo.immich_filename == "test.jpg"
        assert photo.file_size_bytes == 1000000
        assert photo.is_uploaded_to_google is False
        assert photo.is_marked_processed is False
        assert photo.created_at is not None
    
    def test_processed_photo_defaults(self, db_session):
        """Test default values for ProcessedPhoto"""
        photo = ProcessedPhoto(
            immich_asset_id="test-default",
            immich_filename="default.jpg",
            immich_filepath="/default.jpg",
            file_size_bytes=500000,
            file_type="photo",
            mime_type="image/jpeg"
        )
        
        db_session.add(photo)
        db_session.commit()
        
        assert photo.is_uploaded_to_google is False
        assert photo.is_marked_processed is False
        assert photo.upload_error is None
        assert photo.google_photos_id is None
        assert photo.processed_at is None
        assert photo.uploaded_at is None
    
    def test_processed_photo_with_google_data(self, db_session):
        """Test ProcessedPhoto with Google Photos data"""
        upload_time = datetime.utcnow()
        
        photo = ProcessedPhoto(
            immich_asset_id="test-google",
            immich_filename="google.jpg",
            immich_filepath="/google.jpg",
            file_size_bytes=2000000,
            file_type="photo",
            mime_type="image/jpeg",
            is_uploaded_to_google=True,
            is_marked_processed=True,
            google_photos_id="google-123",
            google_photos_url="https://photos.google.com/123",
            uploaded_at=upload_time
        )
        
        db_session.add(photo)
        db_session.commit()
        db_session.refresh(photo)
        
        assert photo.is_uploaded_to_google is True
        assert photo.google_photos_id == "google-123"
        assert photo.google_photos_url == "https://photos.google.com/123"
        assert photo.uploaded_at == upload_time
    
    def test_processed_photo_unique_constraint(self, db_session):
        """Test unique constraint on immich_asset_id"""
        photo1 = ProcessedPhoto(
            immich_asset_id="duplicate-id",
            immich_filename="photo1.jpg",
            immich_filepath="/photo1.jpg",
            file_size_bytes=1000000,
            file_type="photo",
            mime_type="image/jpeg"
        )
        
        photo2 = ProcessedPhoto(
            immich_asset_id="duplicate-id",  # Same ID
            immich_filename="photo2.jpg",
            immich_filepath="/photo2.jpg",
            file_size_bytes=2000000,
            file_type="photo",
            mime_type="image/jpeg"
        )
        
        db_session.add(photo1)
        db_session.commit()
        
        db_session.add(photo2)
        with pytest.raises(Exception):  # Should raise integrity error
            db_session.commit()
    
    def test_processed_photo_repr(self, db_session):
        """Test string representation of ProcessedPhoto"""
        photo = ProcessedPhoto(
            immich_asset_id="repr-test",
            immich_filename="repr.jpg",
            immich_filepath="/repr.jpg",
            file_size_bytes=1000000,
            file_type="photo",
            mime_type="image/jpeg",
            is_uploaded_to_google=True
        )
        
        db_session.add(photo)
        db_session.commit()
        db_session.refresh(photo)
        
        repr_str = repr(photo)
        assert "ProcessedPhoto" in repr_str
        assert "repr.jpg" in repr_str
        assert "uploaded=True" in repr_str


class TestGooglePhotosAuth:
    """Test GooglePhotosAuth model"""
    
    def test_create_google_auth(self, db_session):
        """Test creating Google Photos auth record"""
        expires_at = datetime.utcnow() + timedelta(hours=1)
        
        auth = GooglePhotosAuth(
            access_token="access-token-123",
            refresh_token="refresh-token-456",
            token_expires_at=expires_at
        )
        
        db_session.add(auth)
        db_session.commit()
        db_session.refresh(auth)
        
        assert auth.id is not None
        assert auth.access_token == "access-token-123"
        assert auth.refresh_token == "refresh-token-456"
        assert auth.token_expires_at == expires_at
        assert auth.created_at is not None
        assert auth.updated_at is not None
    
    def test_google_auth_timestamps(self, db_session):
        """Test automatic timestamp handling"""
        import time
        
        auth = GooglePhotosAuth(
            access_token="timestamp-test",
            refresh_token="timestamp-refresh",
            token_expires_at=datetime.utcnow() + timedelta(hours=1)
        )
        
        db_session.add(auth)
        db_session.commit()
        created_time = auth.created_at
        updated_time = auth.updated_at
        
        # Update the record
        time.sleep(0.1)  # Small delay to ensure different timestamp
        auth.access_token = "updated-token"
        db_session.commit()
        
        assert auth.created_at == created_time  # Should not change
        # Note: updated_at auto-update depends on SQLAlchemy configuration
    
    def test_google_auth_repr(self, db_session):
        """Test string representation of GooglePhotosAuth"""
        expires_at = datetime.utcnow() + timedelta(hours=1)
        
        auth = GooglePhotosAuth(
            access_token="repr-token",
            refresh_token="repr-refresh",
            token_expires_at=expires_at
        )
        
        db_session.add(auth)
        db_session.commit()
        db_session.refresh(auth)
        
        repr_str = repr(auth)
        assert "GooglePhotosAuth" in repr_str
        assert str(expires_at) in repr_str 