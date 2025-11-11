"""Twitter/X crawler using Twitter API v2"""
from typing import List, Dict, Any
from datetime import datetime
import tweepy

from .base_crawler import BaseCrawler
from ..config_loader import env


class TwitterCrawler(BaseCrawler):
    """Twitter/X data crawler"""

    def __init__(self, bearer_token: str = None):
        super().__init__("twitter")
        self.bearer_token = bearer_token or env.TWITTER_BEARER_TOKEN

        if not self.bearer_token:
            raise ValueError("Twitter bearer token not provided")

        self.client = tweepy.Client(bearer_token=self.bearer_token)

    def search(self, keyword: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Search for tweets by keyword

        Args:
            keyword: Search keyword
            max_results: Maximum number of results

        Returns:
            List of tweet posts
        """
        posts = []

        try:
            # Search recent tweets
            tweets = self.client.search_recent_tweets(
                query=f"{keyword} lang:vi -is:retweet",
                max_results=min(max_results, 100),
                tweet_fields=['created_at', 'author_id', 'public_metrics'],
                user_fields=['username', 'name']
            )

            if tweets.data:
                for tweet in tweets.data:
                    formatted_post = self.format_post({
                        'id': tweet.id,
                        'text': tweet.text,
                        'created_at': tweet.created_at,
                        'author_id': tweet.author_id,
                        'metrics': tweet.public_metrics
                    })
                    formatted_post['keywords'] = keyword
                    posts.append(formatted_post)

        except Exception as e:
            print(f"Twitter API error: {e}")

        return posts

    def get_comments(self, tweet_id: str, max_comments: int = 100) -> List[Dict[str, Any]]:
        """
        Get replies to a tweet (Twitter API v2 limitation: expensive)

        Args:
            tweet_id: Tweet ID
            max_comments: Maximum number of comments

        Returns:
            List of reply tweets
        """
        # Note: Getting replies in Twitter API v2 is complex and requires
        # searching for tweets that are replies to the original tweet
        comments = []

        try:
            # This is a simplified version - in production, you'd need more logic
            tweets = self.client.search_recent_tweets(
                query=f"conversation_id:{tweet_id}",
                max_results=min(max_comments, 100),
                tweet_fields=['created_at', 'author_id', 'in_reply_to_user_id']
            )

            if tweets.data:
                for tweet in tweets.data:
                    if tweet.id != int(tweet_id):  # Exclude original tweet
                        comments.append({
                            'post_id': f"twitter_{tweet.id}",
                            'content': tweet.text,
                            'source': 'twitter',
                            'url': f"https://twitter.com/i/web/status/{tweet.id}",
                            'author': str(tweet.author_id),
                            'timestamp': tweet.created_at,
                            'keywords': ''
                        })

        except Exception as e:
            print(f"Error fetching replies: {e}")

        return comments

    def _extract_post_id(self, raw_post: Dict) -> str:
        return f"twitter_{raw_post['id']}"

    def _extract_content(self, raw_post: Dict) -> str:
        return raw_post.get('text', '')

    def _extract_url(self, raw_post: Dict) -> str:
        return f"https://twitter.com/i/web/status/{raw_post['id']}"

    def _extract_author(self, raw_post: Dict) -> str:
        return str(raw_post.get('author_id', ''))

    def _extract_timestamp(self, raw_post: Dict) -> datetime:
        created_at = raw_post.get('created_at')
        if isinstance(created_at, datetime):
            return created_at
        elif created_at:
            return datetime.fromisoformat(str(created_at).replace('Z', '+00:00'))
        return datetime.now()
