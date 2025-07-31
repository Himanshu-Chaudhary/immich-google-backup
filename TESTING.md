# 🧪 Comprehensive Testing Guide

This guide covers all testing approaches for the **Immich Google Photos Backup** application, including unit tests, integration tests, and end-to-end testing strategies.

## 📋 **Test Coverage Overview**

### **Backend Tests (Python/FastAPI)**
- ✅ **Database Models** - SQLAlchemy model validation and constraints
- ✅ **Service Layer** - Business logic for Immich, Google Photos, and Scheduler services  
- ✅ **API Endpoints** - All REST API endpoints with various scenarios
- ✅ **Authentication** - Google OAuth flow and token management
- ✅ **Job Scheduling** - Automatic scan and upload job functionality
- ✅ **Error Handling** - Comprehensive error scenarios and edge cases

### **Frontend Tests (React/TypeScript)**
- ✅ **Component Rendering** - All React components render correctly
- ✅ **User Interactions** - Button clicks, form submissions, navigation
- ✅ **API Integration** - Service calls and data handling
- ✅ **State Management** - Component state changes and effects
- ✅ **Error Handling** - UI error states and user feedback

---

## 🚀 **Running Backend Tests**

### **Quick Start**
```bash
cd backend

# Install test dependencies
python test_runner.py --install-deps

# Run all tests
python test_runner.py

# Run with coverage
python test_runner.py --coverage

# Run specific test pattern
python test_runner.py --pattern "test_immich" --verbose
```

### **Manual pytest Commands**
```bash
# Install dependencies
pip install -r requirements-test.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html --cov-report=term-missing

# Run specific test files
pytest tests/test_models.py
pytest tests/test_immich_service.py -v

# Run tests matching pattern
pytest -k "test_upload" -v
```

### **Backend Test Structure**
```
backend/tests/
├── conftest.py              # Test fixtures and configuration
├── test_models.py           # Database model tests
├── test_immich_service.py   # Immich API integration tests
├── test_google_photos_service.py  # Google Photos API tests
├── test_scheduler_service.py # Job scheduling tests
└── test_api_endpoints.py    # FastAPI endpoint tests
```

---

## 🎨 **Running Frontend Tests**

### **Quick Start**
```bash
cd frontend

# Install dependencies
npm install

# Run all tests
npm test

# Run with coverage
npm run test:coverage

# Run tests in CI mode
npm test -- --watchAll=false
```

### **Frontend Test Structure**
```
frontend/src/
├── setupTests.ts                    # Jest configuration
├── mocks/
│   ├── server.ts                   # MSW server setup
│   └── handlers.ts                 # API response mocks
└── components/__tests__/
    ├── Dashboard.test.tsx          # Dashboard component tests
    ├── PhotoScanner.test.tsx       # Photo scanning UI tests
    ├── AuthStatus.test.tsx         # Authentication UI tests
    └── JobManager.test.tsx         # Job management UI tests
```

---

## 📊 **Test Categories & What They Cover**

### **1. Database Model Tests (`test_models.py`)**
**Purpose**: Validate database schema and model behavior

**Tests Include**:
- ✅ Model creation and field validation
- ✅ Default values and constraints
- ✅ Unique constraints (asset IDs)
- ✅ Relationships and foreign keys
- ✅ Timestamp auto-generation
- ✅ String representations (`__repr__`)

**Example Test Cases**:
```python
def test_processed_photo_unique_constraint()  # Ensures no duplicate asset IDs
def test_google_auth_timestamps()            # Validates auto-timestamps
def test_processed_photo_with_google_data()  # Tests complete photo metadata
```

### **2. Immich Service Tests (`test_immich_service.py`)**
**Purpose**: Test integration with Immich API

**Tests Include**:
- ✅ Service initialization and configuration
- ✅ API authentication headers
- ✅ Asset retrieval from Immich
- ✅ Photo/video downloads
- ✅ Size filtering logic (10MB photos, 25MB videos)
- ✅ HTTP error handling
- ✅ Network failure scenarios

**Example Test Cases**:
```python
def test_get_all_assets_success()      # Successful asset retrieval
def test_filter_assets_by_size()       # Size limit enforcement
def test_download_asset_error()        # Network error handling
```

### **3. Google Photos Service Tests (`test_google_photos_service.py`)**
**Purpose**: Test Google Photos API integration and OAuth

**Tests Include**:
- ✅ OAuth URL generation
- ✅ Token exchange and storage
- ✅ Token refresh logic
- ✅ Authentication status checks
- ✅ Media upload functionality
- ✅ API error handling
- ✅ Quota limit responses

**Example Test Cases**:
```python
def test_handle_oauth_callback_success()  # OAuth flow completion
def test_upload_media_success()          # Successful photo upload
def test_upload_media_quota_exceeded()   # API limit handling
```

### **4. Scheduler Service Tests (`test_scheduler_service.py`)**
**Purpose**: Test automatic job scheduling and execution

**Tests Include**:
- ✅ Job configuration from environment
- ✅ Auto-scan job execution
- ✅ Auto-upload job execution
- ✅ Job pause/resume functionality
- ✅ Error handling in background jobs
- ✅ Database updates from jobs
- ✅ Authentication checks for uploads

**Example Test Cases**:
```python
def test_auto_scan_job_success()           # Successful automatic scanning
def test_auto_upload_job_not_authenticated() # Upload without auth
def test_pause_job_success()               # Job control functionality
```

### **5. API Endpoint Tests (`test_api_endpoints.py`)**
**Purpose**: Test all REST API endpoints end-to-end

**Tests Include**:
- ✅ Basic endpoints (health, root)
- ✅ Photo scanning endpoint
- ✅ Upload functionality
- ✅ Mark as processed
- ✅ Statistics retrieval  
- ✅ Google authentication flow
- ✅ Job management endpoints
- ✅ Log retrieval
- ✅ Request validation
- ✅ Error responses

**Example Test Cases**:
```python
def test_scan_success()                    # /scan endpoint
def test_upload_not_authenticated()        # Upload security
def test_get_job_status_no_scheduler()     # Job endpoint edge cases
```

### **6. Frontend Component Tests**
**Purpose**: Test React UI components and user interactions

**Tests Include**:
- ✅ Component rendering
- ✅ Loading states
- ✅ Data display
- ✅ User interactions (clicks, form inputs)
- ✅ Navigation
- ✅ Error handling
- ✅ API integration
- ✅ State management

**Example Test Cases**:
```javascript
test('displays stats correctly after loading')  // Dashboard data rendering
test('handles photo selection')                  // PhotoScanner interactions
test('successful authentication flow')           // AuthStatus OAuth
```

---

## 🎯 **Test Scenarios & Edge Cases**

### **Authentication Scenarios**
- ✅ Valid OAuth flow completion
- ✅ Invalid authorization codes
- ✅ Expired token refresh
- ✅ Missing authentication for uploads
- ✅ Token revocation

### **File Processing Scenarios**
- ✅ Photos within size limits
- ✅ Videos within size limits
- ✅ Files exceeding size limits
- ✅ Duplicate asset detection
- ✅ Missing files in Immich
- ✅ Download failures

### **API Error Scenarios**
- ✅ Network connectivity issues
- ✅ Immich server unavailable
- ✅ Google Photos API quota exceeded
- ✅ Invalid API responses
- ✅ Malformed request data
- ✅ Database connection failures

### **Job Scheduling Scenarios**
- ✅ Auto-scan with new photos
- ✅ Auto-scan with no new photos
- ✅ Auto-upload when authenticated
- ✅ Auto-upload when not authenticated
- ✅ Job pause/resume operations
- ✅ Manual job triggering

---

## 📈 **Coverage Goals & Metrics**

### **Backend Coverage Targets**
- **Overall**: 85%+
- **Models**: 90%+ (critical data integrity)
- **Services**: 85%+ (core business logic)
- **API Endpoints**: 80%+ (user-facing functionality)

### **Frontend Coverage Targets**
- **Overall**: 70%+
- **Components**: 75%+ (UI functionality)
- **Services**: 85%+ (API integration)

### **Critical Paths (100% Coverage Required)**
- Authentication flows
- Photo upload logic
- Database operations
- Size filtering logic
- Error handling

---

## 🔧 **Test Configuration**

### **Backend Configuration (`pytest.ini`)**
```ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
addopts = -v --tb=short --cov=. --cov-report=html --cov-report=term-missing
asyncio_mode = auto
```

### **Frontend Configuration (`package.json`)**
```json
{
  "jest": {
    "collectCoverageFrom": [
      "src/**/*.{js,jsx,ts,tsx}",
      "!src/index.tsx"
    ],
    "coverageThreshold": {
      "global": {
        "branches": 70,
        "functions": 70,
        "lines": 70,
        "statements": 70
      }
    }
  }
}
```

---

## 🚨 **Common Test Issues & Solutions**

### **Backend Issues**

**Problem**: `ImportError: No module named 'main'`
**Solution**: Ensure you're running tests from the `backend/` directory

**Problem**: Database connection errors
**Solution**: Tests use SQLite by default; check `conftest.py` fixtures

**Problem**: Async test failures
**Solution**: Use `@pytest.mark.asyncio` decorator for async functions

### **Frontend Issues**

**Problem**: Component import errors
**Solution**: Install dependencies with `npm install`

**Problem**: MSW network errors
**Solution**: Check `mocks/handlers.ts` for correct endpoint URLs

**Problem**: React Router errors in tests
**Solution**: Wrap components in `<BrowserRouter>` for tests

---

## 🎬 **End-to-End Testing Strategy**

### **Manual E2E Test Scenarios**

1. **Complete Upload Flow**:
   - Start Docker containers
   - Authenticate with Google Photos
   - Scan for photos
   - Select and upload photos
   - Verify in Google Photos

2. **Automatic Job Flow**:
   - Enable auto-scan and auto-upload
   - Add new photos to Immich
   - Wait for scheduled jobs
   - Verify automatic processing

3. **Error Recovery Flow**:
   - Disconnect from Google Photos
   - Attempt upload (should fail gracefully)
   - Reconnect and retry
   - Verify successful recovery

### **Docker Testing**
```bash
# Build and run tests in Docker environment
docker-compose -f docker-compose.test.yml up --build

# Run specific test suites
docker-compose exec backend python test_runner.py --coverage
docker-compose exec frontend npm run test:coverage
```

---

## 📝 **Writing New Tests**

### **Backend Test Template**
```python
import pytest
from unittest.mock import Mock, patch, AsyncMock

class TestNewFeature:
    """Test new feature functionality"""
    
    def test_new_feature_success(self, db_session):
        """Test successful case"""
        # Setup
        # Execute
        # Assert
        
    def test_new_feature_error(self, db_session):
        """Test error case"""
        # Setup error condition
        # Execute
        # Assert error handling
```

### **Frontend Test Template**
```typescript
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import NewComponent from '../NewComponent';

describe('NewComponent', () => {
  it('renders correctly', () => {
    render(<NewComponent />);
    expect(screen.getByText('Expected Text')).toBeInTheDocument();
  });
  
  it('handles user interaction', async () => {
    render(<NewComponent />);
    fireEvent.click(screen.getByText('Button'));
    await waitFor(() => {
      expect(screen.getByText('Result')).toBeInTheDocument();
    });
  });
});
```

---

## 🎯 **Test Quality Guidelines**

### **Good Test Characteristics**
- ✅ **Fast**: Tests run quickly (< 5 seconds per test)
- ✅ **Independent**: Tests don't depend on each other
- ✅ **Repeatable**: Same results every time
- ✅ **Clear**: Test purpose is obvious from name
- ✅ **Thorough**: Cover happy path and edge cases

### **Test Naming Convention**
```
test_[function]_[scenario]_[expected_result]

Examples:
test_upload_photos_success()
test_upload_photos_not_authenticated()
test_scan_photos_with_size_filtering()
```

### **Arrange-Act-Assert Pattern**
```python
def test_example():
    # Arrange - Set up test data
    mock_data = {...}
    
    # Act - Execute the function
    result = function_under_test(mock_data)
    
    # Assert - Verify the outcome
    assert result.success is True
    assert result.data == expected_data
```

---

This comprehensive testing guide ensures **every feature** is thoroughly tested across all layers of the application, providing confidence in the reliability and robustness of the Immich Google Photos Backup system! 🚀 