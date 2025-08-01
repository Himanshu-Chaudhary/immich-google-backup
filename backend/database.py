import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base

# Get database URL from environment, with fallback for local testing
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:////app/data/app.db")

# For local testing, use relative paths instead of absolute /app paths
if DATABASE_URL.startswith("sqlite:////app/") and not os.path.exists("/app"):
    DATABASE_URL = DATABASE_URL.replace("sqlite:////app/data/", "sqlite:///./data/")

# Ensure data directory exists (handle both Docker and local paths)
data_dir = "/app/data" if DATABASE_URL.startswith("sqlite:////app/") else "./data"
os.makedirs(data_dir, exist_ok=True)

# Create engine with absolute path
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_database():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_database():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine) 