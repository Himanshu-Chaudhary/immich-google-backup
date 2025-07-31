#!/usr/bin/env python3
"""
Master test runner for Immich Google Photos Backup
Runs both backend and frontend tests with comprehensive reporting
"""

import os
import sys
import subprocess
import json
from pathlib import Path
from datetime import datetime

def print_header(title):
    """Print formatted header"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def print_section(title):
    """Print formatted section"""
    print("\n" + "-" * 40)
    print(f"  {title}")
    print("-" * 40)

def run_backend_tests():
    """Run backend tests with pytest"""
    print_section("🐍 Running Backend Tests")
    
    backend_dir = Path("backend")
    if not backend_dir.exists():
        print("❌ Backend directory not found")
        return False
    
    os.chdir(backend_dir)
    
    # Check if dependencies are installed
    try:
        import pytest
    except ImportError:
        print("📦 Installing backend test dependencies...")
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements-test.txt"
        ], check=True)
    
    # Run tests with coverage
    cmd = [
        sys.executable, "-m", "pytest",
        "--cov=.",
        "--cov-report=html",
        "--cov-report=term-missing",
        "--cov-report=json",
        "-v"
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Backend tests passed!")
        
        # Parse coverage
        if os.path.exists("coverage.json"):
            with open("coverage.json") as f:
                coverage_data = json.load(f)
                coverage_percent = coverage_data.get("totals", {}).get("percent_covered", 0)
                print(f"📊 Backend Coverage: {coverage_percent:.1f}%")
        
        os.chdir("..")
        return True
        
    except subprocess.CalledProcessError as e:
        print("❌ Backend tests failed!")
        print(e.stdout)
        print(e.stderr)
        os.chdir("..")
        return False

def run_frontend_tests():
    """Run frontend tests with Jest"""
    print_section("⚛️  Running Frontend Tests")
    
    frontend_dir = Path("frontend")
    if not frontend_dir.exists():
        print("❌ Frontend directory not found")
        return False
    
    os.chdir(frontend_dir)
    
    # Check if node_modules exists
    if not Path("node_modules").exists():
        print("📦 Installing frontend dependencies...")
        subprocess.run(["npm", "install"], check=True)
    
    # Run tests with coverage
    cmd = ["npm", "run", "test:coverage"]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Frontend tests passed!")
        
        # Parse coverage from output (Jest outputs coverage summary)
        output_lines = result.stdout.split('\n')
        for line in output_lines:
            if 'All files' in line and '%' in line:
                print(f"📊 Frontend Coverage: {line.strip()}")
                break
        
        os.chdir("..")
        return True
        
    except subprocess.CalledProcessError as e:
        print("❌ Frontend tests failed!")
        print(e.stdout)
        print(e.stderr)
        os.chdir("..")
        return False

def generate_test_report(backend_success, frontend_success):
    """Generate comprehensive test report"""
    print_section("📋 Test Report Summary")
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    report = {
        "timestamp": timestamp,
        "backend": {
            "status": "PASSED" if backend_success else "FAILED",
            "coverage_report": "backend/htmlcov/index.html" if backend_success else None
        },
        "frontend": {
            "status": "PASSED" if frontend_success else "FAILED", 
            "coverage_report": "frontend/coverage/lcov-report/index.html" if frontend_success else None
        },
        "overall_status": "PASSED" if (backend_success and frontend_success) else "FAILED"
    }
    
    # Save report
    with open("test_report.json", "w") as f:
        json.dump(report, f, indent=2)
    
    # Print summary
    print(f"📅 Test Run: {timestamp}")
    print(f"🐍 Backend: {'✅ PASSED' if backend_success else '❌ FAILED'}")
    print(f"⚛️  Frontend: {'✅ PASSED' if frontend_success else '❌ FAILED'}")
    print(f"📊 Overall: {'✅ PASSED' if report['overall_status'] == 'PASSED' else '❌ FAILED'}")
    
    if backend_success:
        print(f"📂 Backend Coverage: backend/htmlcov/index.html")
    if frontend_success:
        print(f"📂 Frontend Coverage: frontend/coverage/lcov-report/index.html")
    
    print(f"📄 Full Report: test_report.json")
    
    return report['overall_status'] == 'PASSED'

def main():
    """Main test runner"""
    print_header("🧪 Immich Google Photos Backup - Test Suite")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Store original directory
    original_dir = os.getcwd()
    
    try:
        # Run backend tests
        backend_success = run_backend_tests()
        
        # Return to original directory
        os.chdir(original_dir)
        
        # Run frontend tests
        frontend_success = run_frontend_tests()
        
        # Return to original directory
        os.chdir(original_dir)
        
        # Generate report
        overall_success = generate_test_report(backend_success, frontend_success)
        
        print_header("🎯 Test Execution Complete")
        
        if overall_success:
            print("🎉 All tests passed! Your application is ready for deployment.")
            return 0
        else:
            print("⚠️  Some tests failed. Please review the output above.")
            return 1
            
    except KeyboardInterrupt:
        print("\n⏹️  Test execution interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        return 1
    finally:
        # Always return to original directory
        os.chdir(original_dir)

if __name__ == "__main__":
    sys.exit(main()) 