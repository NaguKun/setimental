"""Sentiment analysis model using PhoBERT"""
import torch
import numpy as np
from typing import List, Dict, Union, Optional
from pathlib import Path
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    pipeline
)

from ..config_loader import config, env
from ..preprocessing.text_processor import VietnameseTextProcessor


class SentimentAnalyzer:
    """Sentiment analyzer using PhoBERT"""

    def __init__(self, model_name: Optional[str] = None, device: Optional[str] = None):
        """
        Initialize sentiment analyzer

        Args:
            model_name: Model name or path (default: from config)
            device: Device to use ('cpu' or 'cuda')
        """
        self.model_name = model_name or env.MODEL_NAME
        self.device = device or env.DEVICE
        self.max_length = env.MAX_LENGTH

        # Check if CUDA is available
        if self.device == 'cuda' and not torch.cuda.is_available():
            print("CUDA not available, falling back to CPU")
            self.device = 'cpu'

        # Initialize text processor
        self.text_processor = VietnameseTextProcessor()

        # Load model and tokenizer
        self.tokenizer = None
        self.model = None
        self.pipeline = None

        # Sentiment labels
        self.labels = config.get('sentiment.labels', {
            0: 'negative',
            1: 'neutral',
            2: 'positive'
        })

    def load_model(self, model_path: Optional[str] = None):
        """
        Load model from path or Hugging Face

        Args:
            model_path: Path to saved model (if None, load from HF)
        """
        try:
            load_path = model_path or env.MODEL_PATH

            # Check if local model exists
            if Path(load_path).exists():
                print(f"Loading model from {load_path}")
                self.tokenizer = AutoTokenizer.from_pretrained(load_path)
                self.model = AutoModelForSequenceClassification.from_pretrained(load_path)
            else:
                print(f"Loading model from Hugging Face: {self.model_name}")
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                # For base model, we'll need to train it first
                # For now, load a pre-trained sentiment model if available
                try:
                    self.model = AutoModelForSequenceClassification.from_pretrained(
                        self.model_name,
                        num_labels=3
                    )
                except Exception:
                    # If no pretrained sentiment model, use base model
                    print("No pretrained sentiment model found. You'll need to train the model first.")
                    self.model = AutoModelForSequenceClassification.from_pretrained(
                        self.model_name,
                        num_labels=3,
                        ignore_mismatched_sizes=True
                    )

            self.model.to(self.device)
            self.model.eval()

            # Create pipeline for easier inference
            self.pipeline = pipeline(
                "sentiment-analysis",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == 'cuda' else -1,
                return_all_scores=True
            )

            print(f"Model loaded successfully on {self.device}")

        except Exception as e:
            print(f"Error loading model: {e}")
            raise

    def preprocess(self, text: str) -> str:
        """Preprocess text for model"""
        return self.text_processor.process(text, tokenize=True)

    def predict(self, text: Union[str, List[str]],
                preprocess: bool = True) -> Union[Dict, List[Dict]]:
        """
        Predict sentiment for text(s)

        Args:
            text: Single text or list of texts
            preprocess: Whether to preprocess text

        Returns:
            Prediction results with scores
        """
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        # Handle single text
        is_single = isinstance(text, str)
        texts = [text] if is_single else text

        # Preprocess if needed
        if preprocess:
            texts = [self.preprocess(t) for t in texts]

        # Get predictions
        with torch.no_grad():
            results = self.pipeline(texts)

        # Format results
        formatted_results = []
        for result in results:
            # result is a list of scores for each label
            scores = {item['label']: item['score'] for item in result}

            # Get predicted label (highest score)
            pred_label_key = max(scores, key=scores.get)

            # Map label to sentiment
            if 'LABEL' in pred_label_key:
                label_id = int(pred_label_key.split('_')[1])
                sentiment_label = self.labels.get(label_id, 'neutral')
            else:
                sentiment_label = pred_label_key.lower()

            formatted_result = {
                'label': sentiment_label,
                'confidence': max(scores.values()),
                'scores': {
                    'positive': scores.get('LABEL_2', 0.0),
                    'neutral': scores.get('LABEL_1', 0.0),
                    'negative': scores.get('LABEL_0', 0.0)
                }
            }
            formatted_results.append(formatted_result)

        return formatted_results[0] if is_single else formatted_results

    def predict_batch(self, texts: List[str],
                     batch_size: int = None,
                     preprocess: bool = True) -> List[Dict]:
        """
        Predict sentiment for batch of texts

        Args:
            texts: List of texts
            batch_size: Batch size for processing
            preprocess: Whether to preprocess texts

        Returns:
            List of prediction results
        """
        batch_size = batch_size or env.BATCH_SIZE

        all_results = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            results = self.predict(batch, preprocess=preprocess)
            all_results.extend(results if isinstance(results, list) else [results])

        return all_results

    def analyze_text(self, text: str) -> Dict:
        """
        Analyze text and return detailed sentiment information

        Args:
            text: Input text

        Returns:
            Detailed analysis result
        """
        prediction = self.predict(text)

        return {
            'text': text,
            'preprocessed': self.preprocess(text),
            'sentiment': prediction['label'],
            'confidence': prediction['confidence'],
            'positive_score': prediction['scores']['positive'],
            'neutral_score': prediction['scores']['neutral'],
            'negative_score': prediction['scores']['negative']
        }

    def save_model(self, save_path: str):
        """Save model and tokenizer"""
        if self.model is None:
            raise RuntimeError("No model to save")

        Path(save_path).mkdir(parents=True, exist_ok=True)
        self.model.save_pretrained(save_path)
        self.tokenizer.save_pretrained(save_path)
        print(f"Model saved to {save_path}")


# Utility function for quick sentiment analysis
def analyze_sentiment(text: str, model: Optional[SentimentAnalyzer] = None) -> Dict:
    """Quick sentiment analysis utility"""
    if model is None:
        model = SentimentAnalyzer()
        model.load_model()

    return model.analyze_text(text)
