"""YouTube crawler using YouTube Data API v3"""
from typing import List, Dict, Any
from datetime import datetime
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .base_crawler import BaseCrawler
from ..config_loader import env


class YouTubeCrawler(BaseCrawler):
    """YouTube data crawler"""

    def __init__(self, api_key: str = None):
        super().__init__("youtube")
        self.api_key = api_key or env.YOUTUBE_API_KEY

        if not self.api_key:
            raise ValueError("YouTube API key not provided")

        self.youtube = build('youtube', 'v3', developerKey=self.api_key)

    def search(self, keyword: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Search for videos by keyword

        Args:
            keyword: Search keyword
            max_results: Maximum number of results

        Returns:
            List of video posts
        """
        posts = []

        try:
            # Search for videos
            search_response = self.youtube.search().list(
                q=keyword,
                part='id,snippet',
                maxResults=min(max_results, 50),  # API limit
                type='video',
                order='date',
                relevanceLanguage='vi'
            ).execute()

            for item in search_response.get('items', []):
                video_id = item['id']['videoId']

                # Get video details (for statistics)
                video_response = self.youtube.videos().list(
                    id=video_id,
                    part='snippet,statistics'
                ).execute()

                if video_response.get('items'):
                    video = video_response['items'][0]
                    formatted_post = self.format_post(video)
                    formatted_post['keywords'] = keyword
                    posts.append(formatted_post)

        except HttpError as e:
            print(f"YouTube API error: {e}")

        return posts

    def get_comments(self, video_id: str, max_comments: int = 100) -> List[Dict[str, Any]]:
        """
        Get comments for a video

        Args:
            video_id: Video ID
            max_comments: Maximum number of comments

        Returns:
            List of comments
        """
        comments = []

        try:
            request = self.youtube.commentThreads().list(
                part='snippet',
                videoId=video_id,
                maxResults=min(max_comments, 100),
                order='relevance',
                textFormat='plainText'
            )

            while request and len(comments) < max_comments:
                response = request.execute()

                for item in response.get('items', []):
                    comment = item['snippet']['topLevelComment']['snippet']
                    comments.append({
                        'post_id': f"youtube_{item['id']}",
                        'content': comment['textDisplay'],
                        'source': 'youtube',
                        'url': f"https://www.youtube.com/watch?v={video_id}&lc={item['id']}",
                        'author': comment['authorDisplayName'],
                        'timestamp': datetime.fromisoformat(comment['publishedAt'].replace('Z', '+00:00')),
                        'keywords': ''
                    })

                # Get next page
                request = self.youtube.commentThreads().list_next(request, response)

        except HttpError as e:
            print(f"Error fetching comments: {e}")

        return comments[:max_comments]

    def _extract_post_id(self, raw_post: Dict) -> str:
        return f"youtube_{raw_post['id']}"

    def _extract_content(self, raw_post: Dict) -> str:
        snippet = raw_post.get('snippet', {})
        title = snippet.get('title', '')
        description = snippet.get('description', '')
        return f"{title}. {description}"

    def _extract_url(self, raw_post: Dict) -> str:
        return f"https://www.youtube.com/watch?v={raw_post['id']}"

    def _extract_author(self, raw_post: Dict) -> str:
        return raw_post.get('snippet', {}).get('channelTitle', '')

    def _extract_timestamp(self, raw_post: Dict) -> datetime:
        published_at = raw_post.get('snippet', {}).get('publishedAt', '')
        if published_at:
            return datetime.fromisoformat(published_at.replace('Z', '+00:00'))
        return datetime.now()
