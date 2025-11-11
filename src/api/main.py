"""FastAPI backend for sentiment analysis dashboard"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from ..models.sentiment_model import SentimentAnalyzer
from ..database.db import db, cache
from ..crawlers import YouTubeCrawler, TwitterCrawler, FacebookCrawler
from ..preprocessing.text_processor import VietnameseTextProcessor
from ..config_loader import env

# Initialize FastAPI
app = FastAPI(
    title="Vietnamese Sentiment Analysis API",
    description="API for analyzing Vietnamese social media sentiment",
    version="0.1.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
sentiment_analyzer = None
text_processor = VietnameseTextProcessor()


# Pydantic models
class TextInput(BaseModel):
    text: str


class BatchTextInput(BaseModel):
    texts: List[str]


class KeywordInput(BaseModel):
    keyword: str
    sources: List[str] = ["youtube", "twitter"]
    max_results: int = 50


class SentimentResponse(BaseModel):
    text: str
    sentiment: str
    confidence: float
    positive_score: float
    neutral_score: float
    negative_score: float


@app.on_event("startup")
async def startup_event():
    """Initialize model on startup"""
    global sentiment_analyzer
    try:
        sentiment_analyzer = SentimentAnalyzer()
        sentiment_analyzer.load_model()
        print("Sentiment analyzer loaded successfully")
    except Exception as e:
        print(f"Warning: Could not load sentiment analyzer: {e}")
        print("API will run with limited functionality")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Vietnamese Sentiment Analysis API",
        "version": "0.1.0",
        "status": "running",
        "model_loaded": sentiment_analyzer is not None
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "model_loaded": sentiment_analyzer is not None
    }


@app.post("/analyze", response_model=SentimentResponse)
async def analyze_text(input_data: TextInput):
    """
    Analyze sentiment for a single text

    Args:
        input_data: Text input

    Returns:
        Sentiment analysis result
    """
    if sentiment_analyzer is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    try:
        result = sentiment_analyzer.analyze_text(input_data.text)
        return SentimentResponse(
            text=input_data.text,
            sentiment=result['sentiment'],
            confidence=result['confidence'],
            positive_score=result['positive_score'],
            neutral_score=result['neutral_score'],
            negative_score=result['negative_score']
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze/batch")
async def analyze_batch(input_data: BatchTextInput):
    """Analyze sentiment for multiple texts"""
    if sentiment_analyzer is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    try:
        results = sentiment_analyzer.predict_batch(input_data.texts)
        return {"results": results, "count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/crawl")
async def crawl_data(keyword_input: KeywordInput, background_tasks: BackgroundTasks):
    """
    Crawl data from social media and analyze sentiment

    Args:
        keyword_input: Keyword and sources to crawl
        background_tasks: Background task handler

    Returns:
        Task status
    """
    background_tasks.add_task(
        crawl_and_analyze,
        keyword_input.keyword,
        keyword_input.sources,
        keyword_input.max_results
    )

    return {
        "status": "started",
        "keyword": keyword_input.keyword,
        "sources": keyword_input.sources,
        "message": "Crawling task started in background"
    }


async def crawl_and_analyze(keyword: str, sources: List[str], max_results: int):
    """Background task to crawl and analyze data"""
    crawlers = {
        'youtube': YouTubeCrawler,
        'twitter': TwitterCrawler,
        'facebook': FacebookCrawler
    }

    all_posts = []

    for source in sources:
        if source not in crawlers:
            continue

        try:
            crawler_class = crawlers[source]

            # Initialize crawler (handle API keys)
            if source == 'youtube' and not env.YOUTUBE_API_KEY:
                print(f"Skipping {source}: API key not configured")
                continue
            if source == 'twitter' and not env.TWITTER_BEARER_TOKEN:
                print(f"Skipping {source}: API key not configured")
                continue

            crawler = crawler_class()
            posts = crawler.search(keyword, max_results=max_results)
            all_posts.extend(posts)

        except Exception as e:
            print(f"Error crawling {source}: {e}")

    # Save posts to database and analyze
    for post in all_posts:
        try:
            # Insert post
            post_id = db.insert_post(post)

            # Analyze sentiment
            if sentiment_analyzer and post_id:
                result = sentiment_analyzer.analyze_text(post['content'])
                db.insert_sentiment({
                    'post_id': post_id,
                    'label': result['sentiment'],
                    'score': result['confidence'],
                    'confidence': result['confidence'],
                    'positive_score': result['positive_score'],
                    'neutral_score': result['neutral_score'],
                    'negative_score': result['negative_score']
                })

        except Exception as e:
            print(f"Error processing post: {e}")

    # Clear cache to refresh dashboard
    cache.clear_pattern("stats:*")


@app.get("/stats")
async def get_statistics(
    keyword: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """Get sentiment statistics"""
    cache_key = f"stats:{keyword}:{start_date}:{end_date}"

    # Check cache
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        stats = db.get_sentiment_stats(keyword, start_date, end_date)

        # Cache for 5 minutes
        cache.set(cache_key, stats, expire=300)

        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/posts")
async def get_posts(
    limit: int = 100,
    source: Optional[str] = None
):
    """Get recent posts"""
    try:
        posts = db.get_recent_posts(limit=limit, source=source)
        return {"posts": posts, "count": len(posts)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sources")
async def get_sources():
    """Get available data sources"""
    return {
        "sources": [
            {
                "name": "youtube",
                "display_name": "YouTube",
                "enabled": bool(env.YOUTUBE_API_KEY)
            },
            {
                "name": "twitter",
                "display_name": "Twitter/X",
                "enabled": bool(env.TWITTER_BEARER_TOKEN)
            },
            {
                "name": "facebook",
                "display_name": "Facebook",
                "enabled": True  # facebook-scraper doesn't need API key
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host=env.API_HOST,
        port=env.API_PORT,
        reload=env.DEBUG
    )
