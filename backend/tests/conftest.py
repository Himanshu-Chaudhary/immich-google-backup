import os
import pytest
import tempfile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from unittest.mock import patch

# Set test environment variables
os.environ.update({
    "DATABASE_URL": "sqlite:///./test.db",
    "IMMICH_API_URL": "http://test-immich:2283/api",
    "IMMICH_API_KEY": "test-api-key",
    "GOOGLE_PHOTOS_CLIENT_ID": "test-client-id",
    "GOOGLE_PHOTOS_CLIENT_SECRET": "test-client-secret",
    "MAX_PHOTO_SIZE_MB": "10",
    "MAX_VIDEO_SIZE_MB": "25",
    "ENABLE_AUTO_SCAN": "false",
    "AUTO_SCAN_INTERVAL_HOURS": "1",
    "ENABLE_AUTO_UPLOAD": "false",
    "AUTO_UPLOAD_BATCH_SIZE": "5",
    "LOG_LEVEL": "DEBUG",
})

from main import app
from database import get_database, init_database
from models import Base, ProcessedPhoto, GooglePhotosAuth


@pytest.fixture(scope="session")
def test_db():
    """Create a test database"""
    engine = create_engine("sqlite:///./test.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test.db"):
        os.remove("./test.db")


@pytest.fixture
def db_session(test_db):
    """Create a database session for testing"""
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_db)
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def client(db_session):
    """Create a test client"""
    def override_get_database():
        yield db_session
    
    app.dependency_overrides[get_database] = override_get_database
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_immich_asset():
    """Sample Immich asset data"""
    return {
        "id": "test-asset-123",
        "originalFileName": "test-photo.jpg",
        "originalPath": "/photos/test-photo.jpg",
        "type": "IMAGE",
        "fileCreatedAt": "2023-12-01T10:00:00Z",
        "fileModifiedAt": "2023-12-01T10:00:00Z",
        "fileSize": 5000000,  # 5MB
        "exifInfo": {"make": "Canon", "model": "EOS R5"}
    }


@pytest.fixture
def sample_processed_photo(db_session):
    """Create a sample processed photo in database"""
    photo = ProcessedPhoto(
        immich_asset_id="test-asset-456",
        immich_filename="existing-photo.jpg",
        immich_filepath="/photos/existing-photo.jpg",
        file_size_bytes=3000000,
        file_type="photo",
        mime_type="image",
        is_uploaded_to_google=True,
        is_marked_processed=True,
        google_photos_id="google-123",
        google_photos_url="https://photos.google.com/photo/123"
    )
    db_session.add(photo)
    db_session.commit()
    db_session.refresh(photo)
    return photo


@pytest.fixture
def sample_google_auth(db_session):
    """Create sample Google Photos auth in database"""
    from datetime import datetime, timedelta
    
    auth = GooglePhotosAuth(
        access_token="test-access-token",
        refresh_token="test-refresh-token",
        token_expires_at=datetime.utcnow() + timedelta(hours=1)
    )
    db_session.add(auth)
    db_session.commit()
    db_session.refresh(auth)
    return auth


@pytest.fixture
def mock_httpx_client():
    """Mock httpx client for API calls"""
    with patch('httpx.AsyncClient') as mock:
        yield mock


@pytest.fixture
def temp_log_file():
    """Create temporary log file for testing"""
    with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.log') as f:
        log_path = f.name
    
    yield log_path
    
    if os.path.exists(log_path):
        os.remove(log_path) 