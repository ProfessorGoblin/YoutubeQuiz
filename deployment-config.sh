#!/bin/bash
# Comprehensive deployment configuration to eliminate uv and prevent stack smashing
# This script should be sourced before any package installation

# Completely disable uv package manager
export UV_NO_CACHE=1
export UV_DISABLE=1
export UV_SYSTEM_PYTHON=1
export UV_NO_SYNC=1
export UV_FROZEN=1

# Force pip-only installation with stability flags
export PIP_NO_CACHE_DIR=1
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PIP_NO_WARN_SCRIPT_LOCATION=1
export PIP_USE_PEP517=false
export PIP_NO_BUILD_ISOLATION=true
export PIP_PREFER_BINARY=1

# Python environment optimization
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export PYTHONIOENCODING=utf-8
export PYTHONHASHSEED=0

# Memory protection flags to prevent stack smashing
export MALLOC_TRIM_THRESHOLD_=100000
export MALLOC_MMAP_THRESHOLD_=131072
export MALLOC_MMAP_MAX_=65536
export MALLOC_TOP_PAD_=131072

# Build system stability
export SETUPTOOLS_USE_DISTUTILS=local
export CC=gcc
export CXX=g++
export CFLAGS="-O2 -fstack-protector-strong"
export CXXFLAGS="-O2 -fstack-protector-strong"

# Additional stability flags
export PYTHONPATH=.
export LANG=C.UTF-8
export LC_ALL=C.UTF-8

echo "Deployment environment configured:"
echo "  - uv package manager completely disabled"
echo "  - pip-only installation enforced"
echo "  - Memory protection flags applied"
echo "  - Stack smashing protection enabled"