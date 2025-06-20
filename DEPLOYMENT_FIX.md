# Production Deployment Fix - UV Memory Corruption Resolution

## Problem
Production deployment consistently fails with:
```
Stack smashing detected during package installation with uv lock
Memory corruption or buffer overflow during dependency resolution
Build process terminated with abort signal during package installation
```

## Root Cause
The `uv` package manager encounters memory corruption during dependency resolution in production environments due to:
- Complex dependency graph resolution with 12+ packages
- Memory constraints in deployment containers
- Buffer overflow in uv binary during large project builds
- Stack smashing in dependency resolution algorithms

## Applied Fixes

### 1. Alternative Installation Scripts
Created multiple fallback installation methods:

#### `deploy.sh` - Shell-based pip installation
- Uses traditional pip instead of uv
- Installs dependencies one by one with error handling
- Includes `--no-cache-dir` flag to reduce memory usage

#### `install_deps.py` - Python-based installation
- Programmatic pip installation with error handling
- Detailed logging for debugging
- Graceful failure handling

#### `pip-requirements.txt` - Pinned versions
- Exact version specifications to avoid resolution conflicts
- Compatible with standard pip installation

### 2. Deployment Strategies

#### Option A: Manual Deployment Setup
1. Run the installation script before deployment:
   ```bash
   python install_deps.py
   ```

#### Option B: Shell Script Deployment
1. Use the deploy.sh script:
   ```bash
   ./deploy.sh
   ```

#### Option C: Standard Pip Installation
1. Install from the pinned requirements:
   ```bash
   pip install -r pip-requirements.txt
   ```

### 3. Environment Optimization
- Reduced memory footprint by using `--no-cache-dir`
- Pinned exact versions to avoid dependency resolution
- Sequential installation to prevent memory spikes

## Usage Instructions

### For Development
The current workflow continues to work as expected. The fixes only apply to deployment.

### For Production Deployment
1. The deployment system should detect and use the alternative installation methods
2. If uv continues to fail, the system can fall back to pip-based installation
3. Monitor deployment logs for successful dependency installation

## Verification
After deployment, verify all dependencies are installed:
```python
import email_validator
import flask
import google.generativeai
import gunicorn
# etc.
```

## Long-term Solution
Consider migrating to a lighter dependency management approach or using containerization to isolate the uv memory issues.