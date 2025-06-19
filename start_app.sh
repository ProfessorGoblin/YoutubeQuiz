#!/bin/bash

# Set up library paths for C++ runtime
export LD_LIBRARY_PATH="/nix/store/$(find /nix/store -name "*glibc*" -type d | head -1)/lib:/nix/store/$(find /nix/store -name "*gcc*" -type d | head -1)/lib:$LD_LIBRARY_PATH"

# Start the application
exec gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app