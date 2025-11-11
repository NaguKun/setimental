"""Text preprocessing for Vietnamese sentiment analysis"""
import re
from typing import List, Optional
from underthesea import word_tokenize
from pyvi import ViTokenizer

from ..config_loader import config


class VietnameseTextProcessor:
    """Vietnamese text preprocessing"""

    def __init__(self):
        self.config = config.preprocessing

    def remove_urls(self, text: str) -> str:
        """Remove URLs from text"""
        if self.config.get('remove_urls', True):
            text = re.sub(r'http\S+|www.\S+', '', text)
        return text

    def remove_mentions(self, text: str) -> str:
        """Remove mentions (@username)"""
        if self.config.get('remove_mentions', True):
            text = re.sub(r'@\w+', '', text)
        return text

    def remove_hashtags(self, text: str) -> str:
        """Remove hashtags (optional, as they can be informative)"""
        if self.config.get('remove_hashtags', False):
            text = re.sub(r'#\w+', '', text)
        return text

    def remove_emoji(self, text: str) -> str:
        """Remove emoji characters"""
        if self.config.get('remove_emoji', False):
            emoji_pattern = re.compile(
                "["
                "\U0001F600-\U0001F64F"  # emoticons
                "\U0001F300-\U0001F5FF"  # symbols & pictographs
                "\U0001F680-\U0001F6FF"  # transport & map symbols
                "\U0001F1E0-\U0001F1FF"  # flags (iOS)
                "\U00002702-\U000027B0"
                "\U000024C2-\U0001F251"
                "]+", flags=re.UNICODE
            )
            text = emoji_pattern.sub(r'', text)
        return text

    def remove_special_chars(self, text: str) -> str:
        """Remove special characters but keep Vietnamese"""
        if self.config.get('remove_special_chars', True):
            # Keep Vietnamese characters, numbers, and basic punctuation
            text = re.sub(r'[^\w\s\.,!?àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]', '', text, flags=re.UNICODE)
        return text

    def normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace"""
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def lowercase(self, text: str) -> str:
        """Convert to lowercase"""
        if self.config.get('lowercase', True):
            return text.lower()
        return text

    def tokenize(self, text: str, method: str = 'underthesea') -> List[str]:
        """
        Tokenize Vietnamese text

        Args:
            text: Input text
            method: 'underthesea' or 'pyvi'

        Returns:
            List of tokens
        """
        if method == 'underthesea':
            return word_tokenize(text, format="text").split()
        elif method == 'pyvi':
            return ViTokenizer.tokenize(text).split()
        else:
            return text.split()

    def process(self, text: str, tokenize: bool = False) -> str:
        """
        Complete preprocessing pipeline

        Args:
            text: Input text
            tokenize: Whether to tokenize the text

        Returns:
            Processed text
        """
        # Basic cleaning
        text = self.remove_urls(text)
        text = self.remove_mentions(text)
        text = self.remove_hashtags(text)
        text = self.remove_emoji(text)
        text = self.remove_special_chars(text)
        text = self.normalize_whitespace(text)
        text = self.lowercase(text)

        # Tokenization (for PhoBERT, we need word-segmented text)
        if tokenize:
            tokens = self.tokenize(text, method='pyvi')
            text = ' '.join(tokens)

        return text

    def batch_process(self, texts: List[str], tokenize: bool = False) -> List[str]:
        """Process a batch of texts"""
        return [self.process(text, tokenize) for text in texts]


# Utility functions
def clean_text(text: str) -> str:
    """Quick clean text utility"""
    processor = VietnameseTextProcessor()
    return processor.process(text, tokenize=False)


def tokenize_text(text: str) -> str:
    """Quick tokenize text utility"""
    processor = VietnameseTextProcessor()
    return processor.process(text, tokenize=True)
