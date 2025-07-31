from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()

class ProcessedPhoto(Base):
    __tablename__ = "processed_photos"
    
    id = Column(Integer, primary_key=True, index=True)
    immich_asset_id = Column(String, unique=True, index=True, nullable=False)
    immich_filename = Column(String, nullable=False)
    immich_filepath = Column(String, nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    file_type = Column(String, nullable=False)  # 'photo' or 'video'
    mime_type = Column(String, nullable=False)
    width = Column(Integer)
    height = Column(Integer)
    duration = Column(Float)  # For videos
    
    # Processing status
    is_uploaded_to_google = Column(Boolean, default=False)
    is_marked_processed = Column(Boolean, default=False)
    upload_error = Column(String, nullable=True)
    
    # Google Photos info
    google_photos_id = Column(String, nullable=True)
    google_photos_url = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    processed_at = Column(DateTime, nullable=True)
    uploaded_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<ProcessedPhoto(id={self.id}, filename={self.immich_filename}, uploaded={self.is_uploaded_to_google})>"

class GooglePhotosAuth(Base):
    __tablename__ = "google_photos_auth"
    
    id = Column(Integer, primary_key=True)
    access_token = Column(String, nullable=False)
    refresh_token = Column(String, nullable=False)
    token_expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<GooglePhotosAuth(id={self.id}, expires_at={self.token_expires_at})>" 