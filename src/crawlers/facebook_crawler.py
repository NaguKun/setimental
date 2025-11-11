"""Facebook crawler (using facebook-scraper for public data)"""
from typing import List, Dict, Any
from datetime import datetime
from facebook_scraper import get_posts

from .base_crawler import BaseCrawler


class FacebookCrawler(BaseCrawler):
    """Facebook public data crawler"""

    def __init__(self):
        super().__init__("facebook")
        # Note: facebook-scraper works without API key for public posts

    def search(self, keyword: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Search for Facebook posts (limited to public pages/groups)

        Note: facebook-scraper doesn't support keyword search directly.
        You need to provide page names or group IDs.

        Args:
            keyword: Page name or group ID
            max_results: Maximum number of results

        Returns:
            List of Facebook posts
        """
        posts = []

        try:
            # Get posts from a page (keyword should be page name)
            for post in get_posts(
                keyword,
                pages=max_results,
                options={"comments": False, "reactors": False}
            ):
                formatted_post = self.format_post(post)
                formatted_post['keywords'] = keyword
                posts.append(formatted_post)

                if len(posts) >= max_results:
                    break

        except Exception as e:
            print(f"Facebook scraper error: {e}")

        return posts

    def get_comments(self, post_id: str, max_comments: int = 100) -> List[Dict[str, Any]]:
        """
        Get comments for a post

        Note: Getting specific post comments with facebook-scraper is limited

        Args:
            post_id: Post ID
            max_comments: Maximum number of comments

        Returns:
            List of comments
        """
        # facebook-scraper has limited support for comments
        # In production, you'd use Facebook Graph API with proper authentication
        print("Comment extraction for Facebook requires Graph API")
        return []

    def _extract_post_id(self, raw_post: Dict) -> str:
        return f"facebook_{raw_post.get('post_id', raw_post.get('post_url', '').split('/')[-1])}"

    def _extract_content(self, raw_post: Dict) -> str:
        text = raw_post.get('text', '')
        return text if text else raw_post.get('post_text', '')

    def _extract_url(self, raw_post: Dict) -> str:
        return raw_post.get('post_url', '')

    def _extract_author(self, raw_post: Dict) -> str:
        return raw_post.get('username', '')

    def _extract_timestamp(self, raw_post: Dict) -> datetime:
        timestamp = raw_post.get('time')
        if isinstance(timestamp, datetime):
            return timestamp
        elif timestamp:
            try:
                return datetime.fromisoformat(str(timestamp))
            except Exception:
                pass
        return datetime.now()
