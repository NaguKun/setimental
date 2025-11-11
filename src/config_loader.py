"""Configuration loader for the application"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Configuration management class"""

    def __init__(self, config_path: str = "config/config.yaml"):
        self.config_path = Path(config_path)
        self._config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key (supports nested keys with dot notation)"""
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k, default)
            else:
                return default

        return value

    @property
    def database(self) -> Dict[str, Any]:
        """Database configuration"""
        return self._config.get('database', {})

    @property
    def model(self) -> Dict[str, Any]:
        """Model configuration"""
        return self._config.get('model', {})

    @property
    def preprocessing(self) -> Dict[str, Any]:
        """Preprocessing configuration"""
        return self._config.get('preprocessing', {})

    @property
    def sentiment(self) -> Dict[str, Any]:
        """Sentiment configuration"""
        return self._config.get('sentiment', {})

    @property
    def crawling(self) -> Dict[str, Any]:
        """Crawling configuration"""
        return self._config.get('crawling', {})

    @property
    def dashboard(self) -> Dict[str, Any]:
        """Dashboard configuration"""
        return self._config.get('dashboard', {})


# Environment variables helper
class EnvConfig:
    """Environment variables configuration"""

    # Database
    SQLITE_DB_PATH = os.getenv('SQLITE_DB_PATH', './data/sentiment.db')
    REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
    REDIS_DB = int(os.getenv('REDIS_DB', 0))

    # API Keys
    YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY', '')
    TWITTER_BEARER_TOKEN = os.getenv('TWITTER_BEARER_TOKEN', '')
    FACEBOOK_ACCESS_TOKEN = os.getenv('FACEBOOK_ACCESS_TOKEN', '')

    # Model
    MODEL_NAME = os.getenv('MODEL_NAME', 'vinai/phobert-base-v2')
    MODEL_PATH = os.getenv('MODEL_PATH', './data/models/sentiment_model')
    MAX_LENGTH = int(os.getenv('MAX_LENGTH', 256))
    BATCH_SIZE = int(os.getenv('BATCH_SIZE', 16))
    DEVICE = os.getenv('DEVICE', 'cpu')

    # API
    API_HOST = os.getenv('API_HOST', '0.0.0.0')
    API_PORT = int(os.getenv('API_PORT', 8000))
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

    # Dashboard
    DASHBOARD_PORT = int(os.getenv('DASHBOARD_PORT', 8501))
    REFRESH_INTERVAL = int(os.getenv('REFRESH_INTERVAL', 60))

    # Crawling
    CRAWL_INTERVAL = int(os.getenv('CRAWL_INTERVAL', 300))
    MAX_POSTS_PER_KEYWORD = int(os.getenv('MAX_POSTS_PER_KEYWORD', 100))


# Global config instance
config = Config()
env = EnvConfig()
