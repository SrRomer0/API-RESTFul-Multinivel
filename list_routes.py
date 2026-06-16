import asyncio
import sys
import os

# Add current directory to path so we can import app
sys.path.append(os.getcwd())

from app.main import app

def list_routes():
    print("Listing all registered routes:")
    for route in app.routes:
        if hasattr(route, "methods"):
            methods = ", ".join(route.methods)
            print(f"{methods} {route.path}")
        else:
            print(f"Mount: {route.path}")

if __name__ == "__main__":
    list_routes()
