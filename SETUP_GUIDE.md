# 🚀 Setup Guide

Complete guide to set up and run the Vietnamese Sentiment Analysis Dashboard.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Running the Application](#running-the-application)
5. [Training Your Model](#training-your-model)
6. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required
- Python 3.10 or higher
- pip (Python package manager)
- Git

### Optional (but recommended)
- CUDA-capable GPU (for faster training/inference)
- Redis (for caching - or use Docker)
- Docker & Docker Compose (easiest deployment)

## Installation

### Step 1: Clone Repository

```bash
git clone <your-repo-url>
cd setimental
```

### Step 2: Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- PyTorch and Transformers (ML libraries)
- FastAPI and Streamlit (backend and frontend)
- Vietnamese NLP tools (underthesea, pyvi)
- And all other dependencies

**Note for GPU users:**
If you have CUDA GPU, install PyTorch with CUDA support:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

## Configuration

### Step 1: Environment Variables

Copy the example environment file:
```bash
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac
```

### Step 2: Edit .env File

Open `.env` and configure:

```env
# Database (default settings work fine)
SQLITE_DB_PATH=./data/sentiment.db
REDIS_HOST=localhost
REDIS_PORT=6379

# Model settings
MODEL_NAME=vinai/phobert-base-v2
DEVICE=cuda  # or cpu if no GPU

# API Keys (get these from respective platforms)
YOUTUBE_API_KEY=your_youtube_api_key_here
TWITTER_BEARER_TOKEN=your_twitter_bearer_token_here
```

### Step 3: Get API Keys (Optional but recommended)

#### YouTube API Key
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable "YouTube Data API v3"
4. Create credentials → API Key
5. Copy the key to `.env`

#### Twitter Bearer Token
1. Apply for developer account: [Twitter Developer Portal](https://developer.twitter.com/)
2. Create an app in the dashboard
3. Go to "Keys and tokens"
4. Generate Bearer Token
5. Copy the token to `.env`

**Note:** Facebook crawler works without API key for public data.

### Step 4: Initialize Database

```bash
python -c "from src.database.db import db; print('Database initialized successfully!')"
```

## Running the Application

### Option 1: Using Docker (Easiest)

**Prerequisites:** Docker and Docker Compose installed

```bash
# Build and start all services
docker-compose up --build

# Or run in background
docker-compose up -d
```

Access:
- **Dashboard:** http://localhost:8501
- **API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

Stop services:
```bash
docker-compose down
```

### Option 2: Manual (Development)

You need 3 terminals:

**Terminal 1: Redis (if not using Docker)**
```bash
# Windows: Download Redis from https://github.com/microsoftarchive/redis/releases
# Linux:
sudo service redis-server start

# Mac:
brew install redis
redis-server
```

**Terminal 2: API Backend**
```bash
# Make sure venv is activated
python run_api.py

# Or directly:
python -m src.api.main
```

**Terminal 3: Streamlit Dashboard**
```bash
# Make sure venv is activated
python run_dashboard.py

# Or directly:
streamlit run dashboard/app.py
```

Access:
- **Dashboard:** http://localhost:8501
- **API:** http://localhost:8000

## Training Your Model

### Using Pre-trained PhoBERT (No training needed)

The default setup uses PhoBERT directly:
```python
from src.models.sentiment_model import SentimentAnalyzer

analyzer = SentimentAnalyzer()
analyzer.load_model()  # Downloads PhoBERT automatically
```

### Fine-tuning on Your Data

#### Step 1: Prepare Dataset

Create a CSV file with columns: `text`, `label`

```csv
text,label
"Sản phẩm tuyệt vời, tôi rất hài lòng",2
"Dịch vụ kém, không đáng tiền",0
"Bình thường, không có gì đặc biệt",1
```

Labels:
- 0 = Negative
- 1 = Neutral
- 2 = Positive

#### Step 2: Train Model

```bash
python -m src.models.train \
    --dataset ./data/your_dataset.csv \
    --output ./data/models/sentiment_model \
    --epochs 5 \
    --batch-size 16 \
    --lr 2e-5
```

**Parameters:**
- `--dataset`: Path to your CSV file
- `--output`: Where to save trained model
- `--epochs`: Number of training epochs (3-10)
- `--batch-size`: Batch size (8, 16, 32)
- `--lr`: Learning rate (1e-5 to 5e-5)

#### Step 3: Use Trained Model

Update `.env`:
```env
MODEL_PATH=./data/models/sentiment_model
```

Restart the API and it will use your trained model.

### Using Public Datasets

**UIT-VSFC (Vietnamese Students' Feedback):**
```python
from datasets import load_dataset
dataset = load_dataset("uitnlp/vietnamese_students_feedback")
```

**VietnameseSentiment:**
```python
# Download from: https://github.com/deepai-solutions/Vietnamese-Sentiment-Analysis
```

## Troubleshooting

### Issue: Model Download Fails

**Solution:**
```bash
# Clear cache
rm -rf ~/.cache/huggingface/  # Linux/Mac
# Windows: Delete C:\Users\<username>\.cache\huggingface\

# Download manually
python -c "from transformers import AutoModel; AutoModel.from_pretrained('vinai/phobert-base-v2')"
```

### Issue: Redis Connection Error

**Solution:**
```bash
# Check if Redis is running
redis-cli ping
# Should return: PONG

# If not running:
# Windows: Start redis-server.exe
# Linux: sudo service redis-server start
# Mac: brew services start redis

# Or disable Redis (less performance):
# In .env, comment out or remove REDIS_HOST
```

### Issue: CUDA Out of Memory

**Solution:**
```bash
# Option 1: Reduce batch size
# In config/config.yaml, set:
model:
  batch_size: 8  # or 4

# Option 2: Use CPU
# In .env:
DEVICE=cpu
```

### Issue: Import Errors

**Solution:**
```bash
# Reinstall dependencies
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall

# Check Python version
python --version  # Should be 3.10+
```

### Issue: API Not Accessible

**Solution:**
```bash
# Check if API is running
curl http://localhost:8000/health

# Check firewall
# Windows: Allow Python through firewall
# Linux: sudo ufw allow 8000

# Try different port
# In .env:
API_PORT=8080
```

### Issue: Dashboard Shows "API Not Running"

**Solution:**
1. Make sure API is running first (Terminal 2)
2. Check API health: `curl http://localhost:8000/health`
3. Update API_URL in `dashboard/app.py` if needed
4. Restart dashboard

### Issue: Crawlers Not Working

**Solution:**
```bash
# Check API keys in .env
cat .env  # Linux/Mac
type .env  # Windows

# Test YouTube API
curl "https://www.googleapis.com/youtube/v3/search?part=snippet&q=test&key=YOUR_KEY"

# Test Twitter API
curl -H "Authorization: Bearer YOUR_TOKEN" "https://api.twitter.com/2/tweets/search/recent?query=test"
```

## Development Tips

### Running Tests
```bash
pytest tests/ -v
```

### Code Formatting
```bash
black src/ dashboard/
flake8 src/ dashboard/
```

### Jupyter Notebooks
```bash
jupyter notebook notebooks/
```

### VS Code Setup
Install extensions:
- Python
- Pylance
- Docker
- Jupyter

## Performance Optimization

### For CPU Users
```yaml
# config/config.yaml
model:
  batch_size: 4
  max_length: 128
```

### For GPU Users
```yaml
# config/config.yaml
model:
  batch_size: 32
  max_length: 256
```

### Enable Caching
Make sure Redis is running for 3x faster API responses.

## Next Steps

1. **Collect Data:** Use the "Crawl Data" page in dashboard
2. **Train Model:** Fine-tune on your domain-specific data
3. **Deploy:** Use Docker Compose for production
4. **Monitor:** Check API docs at `/docs` endpoint
5. **Scale:** Add more workers with Gunicorn

## Support

- **Documentation:** See README.md
- **Issues:** GitHub Issues
- **Examples:** Check `notebooks/example_usage.ipynb`

---

**Happy Analyzing! 📊**
