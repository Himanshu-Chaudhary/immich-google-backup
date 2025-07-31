# 🧪 Quick Test Commands Reference

## **Master Test Runner**
```bash
# Run all tests (backend + frontend)
./run_all_tests.py

# Make scripts executable first (if needed)
chmod +x run_all_tests.py backend/test_runner.py
```

---

## **Backend Tests (Python/FastAPI)**

### **Quick Commands**
```bash
# Navigate to backend
cd backend

# Install test dependencies
python test_runner.py --install-deps

# Run all tests
python test_runner.py

# Run with coverage
python test_runner.py --coverage

# Run specific pattern
python test_runner.py --pattern "test_upload" --verbose
```

### **Manual pytest Commands**
```bash
cd backend

# Install dependencies
pip install -r requirements-test.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html --cov-report=term-missing

# Run specific test files
pytest tests/test_models.py -v
pytest tests/test_immich_service.py -v
pytest tests/test_google_photos_service.py -v
pytest tests/test_scheduler_service.py -v
pytest tests/test_api_endpoints.py -v

# Run tests matching pattern
pytest -k "test_upload" -v
pytest -k "test_auth" -v
pytest -k "test_scan" -v

# Run specific test class
pytest tests/test_models.py::TestProcessedPhoto -v

# Run specific test method
pytest tests/test_immich_service.py::TestImmichService::test_get_all_assets_success -v
```

---

## **Frontend Tests (React/TypeScript)**

### **Quick Commands**
```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Run all tests
npm test

# Run with coverage
npm run test:coverage

# Run in CI mode (no watch)
npm test -- --watchAll=false

# Run specific test file
npm test Dashboard.test.tsx

# Run tests matching pattern
npm test -- --testNamePattern="upload"
```

### **Jest Commands**
```bash
cd frontend

# Run all tests with verbose output
npm test -- --verbose

# Run tests in specific directory
npm test -- src/components/__tests__/

# Run tests with coverage threshold
npm test -- --coverage --coverageThreshold='{"global":{"branches":70,"functions":70,"lines":70,"statements":70}}'

# Update snapshots
npm test -- --updateSnapshot

# Run tests related to changed files
npm test -- --changedSince=main
```

---

## **Docker Test Environment**

### **Complete Docker Testing**
```bash
# Run tests in Docker environment
docker-compose -f docker-compose.test.yml up --build

# View test logs
docker-compose -f docker-compose.test.yml logs

# Run specific service tests
docker-compose -f docker-compose.test.yml up backend-tests
docker-compose -f docker-compose.test.yml up frontend-tests

# Clean up after tests
docker-compose -f docker-compose.test.yml down -v
```

### **Individual Docker Services**
```bash
# Backend tests only
docker-compose -f docker-compose.test.yml up backend-tests

# Frontend tests only
docker-compose -f docker-compose.test.yml up frontend-tests

# View specific service logs
docker-compose -f docker-compose.test.yml logs backend-tests
docker-compose -f docker-compose.test.yml logs frontend-tests
```

---

## **Test Coverage Reports**

### **View Coverage Reports**
```bash
# Backend coverage (after running with --coverage)
open backend/htmlcov/index.html

# Frontend coverage (after running npm run test:coverage)
open frontend/coverage/lcov-report/index.html

# View terminal coverage summary
cat backend/coverage.txt
cat frontend/coverage/coverage-summary.json
```

### **Coverage Commands**
```bash
# Backend - Generate coverage
cd backend && pytest --cov=. --cov-report=html

# Frontend - Generate coverage
cd frontend && npm run test:coverage

# Check coverage meets thresholds
cd backend && pytest --cov=. --cov-fail-under=85
cd frontend && npm test -- --coverage --coverageThreshold='{"global":{"lines":70}}'
```

---

## **Specific Test Categories**

### **Database Tests**
```bash
cd backend
pytest tests/test_models.py -v
pytest -k "ProcessedPhoto" -v
pytest -k "GooglePhotosAuth" -v
```

### **Service Tests**
```bash
cd backend
pytest tests/test_immich_service.py -v
pytest tests/test_google_photos_service.py -v
pytest tests/test_scheduler_service.py -v
```

### **API Tests**
```bash
cd backend
pytest tests/test_api_endpoints.py -v
pytest -k "test_scan" -v
pytest -k "test_upload" -v
pytest -k "test_auth" -v
```

### **Component Tests**
```bash
cd frontend
npm test Dashboard.test.tsx
npm test PhotoScanner.test.tsx
npm test AuthStatus.test.tsx
npm test JobManager.test.tsx
```

---

## **Debug and Development**

### **Debug Test Failures**
```bash
# Backend - Run with detailed output
cd backend && pytest -vvv --tb=long

# Backend - Run specific failing test
cd backend && pytest tests/test_models.py::TestProcessedPhoto::test_create_processed_photo -vvs

# Frontend - Run with debug output
cd frontend && npm test -- --verbose --no-cache

# Frontend - Run specific test
cd frontend && npm test -- --testNamePattern="renders dashboard header"
```

### **Test Development**
```bash
# Backend - Run tests in watch mode (requires pytest-watch)
cd backend && ptw -- -v

# Frontend - Run in watch mode
cd frontend && npm test

# Backend - Run only failed tests from last run
cd backend && pytest --lf -v

# Frontend - Run only changed tests
cd frontend && npm test -- --onlyChanged
```

---

## **Continuous Integration**

### **CI-Ready Commands**
```bash
# Run all tests in CI mode
./run_all_tests.py

# Backend CI
cd backend && python -m pytest --cov=. --cov-report=xml --cov-fail-under=85

# Frontend CI  
cd frontend && npm run test:coverage -- --watchAll=false --ci

# Generate test reports
./run_all_tests.py > test_results.log 2>&1
```

### **Pre-Commit Testing**
```bash
# Quick smoke tests
cd backend && pytest tests/test_models.py -x
cd frontend && npm test -- --testPathPattern="Dashboard" --watchAll=false

# Full test suite (before pushing)
./run_all_tests.py
```

---

## **Performance and Optimization**

### **Fast Test Runs**
```bash
# Backend - Run tests in parallel (requires pytest-xdist)
cd backend && pytest -n auto

# Backend - Exit on first failure
cd backend && pytest -x

# Frontend - Run specific test suites
cd frontend && npm test -- --testPathPattern="components" --watchAll=false
```

### **Memory and Resource Monitoring**
```bash
# Monitor test execution
cd backend && pytest --durations=10

# Profile test performance
cd frontend && npm test -- --verbose --detectLeaks
```

---

## **Common Test Patterns**

### **Test Specific Features**
```bash
# Authentication tests
cd backend && pytest -k "auth" -v
cd frontend && npm test -- --testNamePattern="auth"

# Upload functionality
cd backend && pytest -k "upload" -v  
cd frontend && npm test -- --testNamePattern="upload"

# Error handling
cd backend && pytest -k "error" -v
cd frontend && npm test -- --testNamePattern="error"
```

### **Test by Component**
```bash
# Database layer
cd backend && pytest tests/test_models.py

# Service layer  
cd backend && pytest tests/test_*_service.py

# API layer
cd backend && pytest tests/test_api_endpoints.py

# UI components
cd frontend && npm test -- --testPathPattern="components"
```

---

**💡 Pro Tips:**
- Use `--verbose` for detailed test output
- Use `--coverage` to track code coverage
- Use `-k pattern` to run specific test patterns
- Use `--lf` (last failed) to re-run only failed tests
- Use Docker for isolated test environments
- Run the master test runner `./run_all_tests.py` for comprehensive testing 