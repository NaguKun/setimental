"""Script to run the FastAPI server"""
import uvicorn
from src.config_loader import env

if __name__ == "__main__":
    uvicorn.run(
        "src.api.main:app",
        host=env.API_HOST,
        port=env.API_PORT,
        reload=env.DEBUG
    )
