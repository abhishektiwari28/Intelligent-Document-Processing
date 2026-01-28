#!/usr/bin/env python3
"""
Launch script for the Flask web application
"""
import os
import sys

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from web.app import app

if __name__ == '__main__':
    print("Starting Prospectus AI Web Application...")
    print("Access the application at: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    
    app.run(
        debug=True,
        host='0.0.0.0',
        port=5000
    )