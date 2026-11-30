import uvicorn
import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"==================================================")
    print(f" Starting Sahaj Dak (Wayword) Backend on port {port}")
    print(f" Health check: http://localhost:{port}/health")
    print(f" Bookings API: http://localhost:{port}/api/bookings")
    print(f"==================================================")
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
