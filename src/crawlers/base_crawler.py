"""Base crawler class"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime


class BaseCrawler(ABC):
    """Base class for all crawlers"""

    def __init__(self, source_name: str):
        self.source_name = source_name

    @abstractmethod
    def search(self, keyword: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Search for posts by keyword

        Args:
            keyword: Search keyword
            max_results: Maximum number of results

        Returns:
            List of posts
        """
        pass

    @abstractmethod
    def get_comments(self, post_id: str, max_comments: int = 100) -> List[Dict[str, Any]]:
        """
        Get comments for a post

        Args:
            post_id: Post ID
            max_comments: Maximum number of comments

        Returns:
            List of comments
        """
        pass

    def format_post(self, raw_post: Dict) -> Dict[str, Any]:
        """
        Format raw post data to standard format

        Args:
            raw_post: Raw post data from API

        Returns:
            Formatted post data
        """
        return {
            'post_id': self._extract_post_id(raw_post),
            'content': self._extract_content(raw_post),
            'source': self.source_name,
            'url': self._extract_url(raw_post),
            'author': self._extract_author(raw_post),
            'timestamp': self._extract_timestamp(raw_post),
            'keywords': ''
        }

    @abstractmethod
    def _extract_post_id(self, raw_post: Dict) -> str:
        """Extract post ID from raw data"""
        pass

    @abstractmethod
    def _extract_content(self, raw_post: Dict) -> str:
        """Extract content from raw data"""
        pass

    @abstractmethod
    def _extract_url(self, raw_post: Dict) -> str:
        """Extract URL from raw data"""
        pass

    @abstractmethod
    def _extract_author(self, raw_post: Dict) -> str:
        """Extract author from raw data"""
        pass

    @abstractmethod
    def _extract_timestamp(self, raw_post: Dict) -> datetime:
        """Extract timestamp from raw data"""
        pass
