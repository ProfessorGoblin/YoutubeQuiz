#!/bin/bash

# Set up library paths for C++ runtime
export LD_LIBRARY_PATH="/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"

# Start the application
exec gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app