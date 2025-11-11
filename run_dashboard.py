"""Script to run the Streamlit dashboard"""
import subprocess
import sys
from src.config_loader import env

if __name__ == "__main__":
    subprocess.run([
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "dashboard/app.py",
        "--server.port",
        str(env.DASHBOARD_PORT),
        "--server.address",
        "0.0.0.0"
    ])
