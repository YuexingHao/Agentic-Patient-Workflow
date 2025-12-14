#!/usr/bin/env python3
"""
Startup script for Novitas Data Processing Pipeline Web Interface.

This script provides a convenient way to start the Flask web application
with proper configuration and environment setup.

Usage:
    python web/run.py
    # Or with custom port:
    FLASK_PORT=8080 python web/run.py
"""

import os
import sys
from pathlib import Path

# Add parent directory to path to allow imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import app after environment is loaded
from web.app import app

if __name__ == "__main__":
    # Get configuration from environment variables
    port = int(os.getenv("FLASK_PORT", 5000))
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    debug = (
        os.getenv("FLASK_ENV") == "development"
        or os.getenv("DEBUG", "false").lower() == "true"
    )

    print("=" * 60)
    print("Novitas Data Processing Pipeline - Web Interface")
    print("=" * 60)
    print(f"Starting server on http://{host}:{port}")
    print(f"Debug mode: {debug}")
    print(f"Environment: {os.getenv('FLASK_ENV', 'production')}")
    print("=" * 60)
    print("\nPress CTRL+C to stop the server\n")

    try:
        app.run(host=host, port=port, debug=debug)
    except KeyboardInterrupt:
        print("\n\nServer stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nError starting server: {e}")
        sys.exit(1)
