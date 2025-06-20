#!/usr/bin/env python3
"""
Stable dependency installer to avoid uv memory corruption issues during deployment
"""
import subprocess
import sys
import os

def install_package(package):
    """Install a single package using pip with error handling"""
    try:
        print(f"Installing {package}...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "--no-cache-dir", "--upgrade", package
        ])
        print(f"✓ Successfully installed {package}")
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install {package}: {e}")
        return False
    return True

def main():
    """Main installation function"""
    print("Starting stable dependency installation...")
    
    # List of dependencies from pyproject.toml
    dependencies = [
        "email-validator>=2.2.0",
        "flask>=3.1.1", 
        "flask-sqlalchemy>=3.1.1",
        "google-generativeai>=0.8.5",
        "gunicorn>=23.0.0",
        "markdown>=3.8",
        "openai>=1.88.0",
        "psycopg2-binary>=2.9.10",
        "requests>=2.32.4",
        "sqlalchemy>=2.0.41",
        "werkzeug>=3.1.3",
        "youtube-transcript-api>=1.1.0"
    ]
    
    # Upgrade pip first
    print("Upgrading pip...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
    
    # Install each dependency
    failed_packages = []
    for package in dependencies:
        if not install_package(package):
            failed_packages.append(package)
    
    if failed_packages:
        print(f"\n✗ Failed to install: {', '.join(failed_packages)}")
        sys.exit(1)
    else:
        print("\n✓ All dependencies installed successfully!")

if __name__ == "__main__":
    main()