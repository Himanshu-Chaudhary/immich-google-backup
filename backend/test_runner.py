#!/usr/bin/env python3
"""
Test runner for Immich Google Photos Backup backend
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

def run_tests(coverage=False, verbose=False, pattern=None):
    """Run backend tests with pytest"""
    
    # Change to backend directory
    backend_dir = Path(__file__).parent
    os.chdir(backend_dir)
    
    # Build pytest command
    cmd = ["python", "-m", "pytest"]
    
    if coverage:
        cmd.extend(["--cov=.", "--cov-report=html", "--cov-report=term-missing"])
    
    if verbose:
        cmd.append("-v")
    
    if pattern:
        cmd.extend(["-k", pattern])
    
    # Add test discovery
    cmd.append("tests/")
    
    print(f"Running command: {' '.join(cmd)}")
    print("-" * 50)
    
    try:
        result = subprocess.run(cmd, check=True)
        print("-" * 50)
        print("✅ All backend tests passed!")
        
        if coverage:
            print("\n📊 Coverage report generated in htmlcov/")
            
        return 0
        
    except subprocess.CalledProcessError as e:
        print("-" * 50)
        print(f"❌ Tests failed with exit code: {e.returncode}")
        return e.returncode
    except FileNotFoundError:
        print("❌ pytest not found. Please install test dependencies:")
        print("pip install -r requirements-test.txt")
        return 1

def install_test_deps():
    """Install test dependencies"""
    backend_dir = Path(__file__).parent
    requirements_test = backend_dir / "requirements-test.txt"
    
    if not requirements_test.exists():
        print("❌ requirements-test.txt not found")
        return 1
        
    cmd = ["pip", "install", "-r", str(requirements_test)]
    print(f"Installing test dependencies: {' '.join(cmd)}")
    
    try:
        subprocess.run(cmd, check=True)
        print("✅ Test dependencies installed successfully")
        return 0
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e.returncode}")
        return e.returncode

def main():
    parser = argparse.ArgumentParser(description="Run backend tests")
    parser.add_argument("--coverage", "-c", action="store_true", 
                      help="Generate coverage report")
    parser.add_argument("--verbose", "-v", action="store_true",
                      help="Verbose output")
    parser.add_argument("--pattern", "-k", type=str,
                      help="Run tests matching pattern")
    parser.add_argument("--install-deps", action="store_true",
                      help="Install test dependencies")
    
    args = parser.parse_args()
    
    if args.install_deps:
        return install_test_deps()
    
    return run_tests(
        coverage=args.coverage,
        verbose=args.verbose,
        pattern=args.pattern
    )

if __name__ == "__main__":
    sys.exit(main()) 