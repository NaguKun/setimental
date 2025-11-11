"""Training script for Vietnamese sentiment analysis model"""
import torch
from torch.utils.data import Dataset, DataLoader
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer,
    EarlyStoppingCallback
)
from datasets import load_dataset, Dataset as HFDataset
from sklearn.model_selection import train_test_split
import numpy as np
from typing import Dict, List
import pandas as pd
from pathlib import Path

from ..config_loader import config, env
from ..preprocessing.text_processor import VietnameseTextProcessor


class SentimentDataset(Dataset):
    """Custom dataset for sentiment analysis"""

    def __init__(self, texts: List[str], labels: List[int],
                 tokenizer, max_length: int = 256):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = self.texts[idx]
        label = self.labels[idx]

        encoding = self.tokenizer(
            text,
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )

        return {
            'input_ids': encoding['input_ids'].flatten(),
            'attention_mask': encoding['attention_mask'].flatten(),
            'labels': torch.tensor(label, dtype=torch.long)
        }


def load_vietnamese_sentiment_data():
    """
    Load Vietnamese sentiment dataset

    You can use:
    - UIT-VSFC (Vietnamese Students' Feedback Corpus)
    - VietnameseSentiment from Hugging Face
    - Your own labeled dataset
    """
    # Example: Load from Hugging Face (replace with actual dataset)
    try:
        # Try loading a public Vietnamese sentiment dataset
        dataset = load_dataset("uitnlp/vietnamese_students_feedback")
        return dataset
    except Exception as e:
        print(f"Could not load dataset: {e}")
        print("Using dummy data for demonstration")

        # Dummy data for demonstration
        texts = [
            "Sản phẩm này rất tốt, tôi rất hài lòng",
            "Dịch vụ tệ, không như mong đợi",
            "Bình thường, không có gì đặc biệt",
            "Tuyệt vời! Sẽ giới thiệu cho bạn bè",
            "Chất lượng kém, không đáng tiền",
        ] * 100  # Repeat for more data

        labels = [2, 0, 1, 2, 0] * 100  # 0: negative, 1: neutral, 2: positive

        df = pd.DataFrame({'text': texts, 'label': labels})
        return HFDataset.from_pandas(df)


def compute_metrics(eval_pred):
    """Compute metrics for evaluation"""
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support

    predictions, labels = eval_pred
    predictions = np.argmax(predictions, axis=1)

    accuracy = accuracy_score(labels, predictions)
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predictions, average='weighted'
    )

    return {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1
    }


def train_model(
    dataset_path: str = None,
    output_dir: str = None,
    num_epochs: int = 5,
    batch_size: int = 16,
    learning_rate: float = 2e-5
):
    """
    Train sentiment analysis model

    Args:
        dataset_path: Path to dataset (CSV or HF dataset)
        output_dir: Output directory for model
        num_epochs: Number of training epochs
        batch_size: Batch size
        learning_rate: Learning rate
    """
    print("=" * 50)
    print("Training Vietnamese Sentiment Analysis Model")
    print("=" * 50)

    # Setup
    output_dir = output_dir or env.MODEL_PATH
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # Load tokenizer and model
    print(f"\nLoading model: {env.MODEL_NAME}")
    tokenizer = AutoTokenizer.from_pretrained(env.MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        env.MODEL_NAME,
        num_labels=3
    )

    # Load and preprocess data
    print("\nLoading dataset...")
    if dataset_path and Path(dataset_path).exists():
        # Load custom dataset
        if dataset_path.endswith('.csv'):
            df = pd.read_csv(dataset_path)
            dataset = HFDataset.from_pandas(df)
        else:
            dataset = load_dataset(dataset_path)
    else:
        # Load default dataset
        dataset = load_vietnamese_sentiment_data()

    # Preprocess text
    print("Preprocessing text...")
    text_processor = VietnameseTextProcessor()

    def preprocess_function(examples):
        # Preprocess text
        if isinstance(examples['text'], list):
            texts = [text_processor.process(text, tokenize=True)
                    for text in examples['text']]
        else:
            texts = [text_processor.process(examples['text'], tokenize=True)]

        # Tokenize
        return tokenizer(
            texts,
            max_length=env.MAX_LENGTH,
            padding='max_length',
            truncation=True
        )

    # Apply preprocessing
    if isinstance(dataset, dict):
        tokenized_dataset = {
            k: v.map(preprocess_function, batched=True)
            for k, v in dataset.items()
        }
        train_dataset = tokenized_dataset.get('train')
        eval_dataset = tokenized_dataset.get('test') or tokenized_dataset.get('validation')
    else:
        tokenized_dataset = dataset.map(preprocess_function, batched=True)
        # Split if no validation set
        split = tokenized_dataset.train_test_split(test_size=0.2)
        train_dataset = split['train']
        eval_dataset = split['test']

    # Training arguments
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=num_epochs,
        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size,
        learning_rate=learning_rate,
        weight_decay=0.01,
        logging_dir=f"{output_dir}/logs",
        logging_steps=10,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        greater_is_better=True,
        save_total_limit=3,
        warmup_steps=500,
        fp16=torch.cuda.is_available(),  # Use mixed precision if GPU available
    )

    # Initialize trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=3)]
    )

    # Train
    print("\nStarting training...")
    trainer.train()

    # Evaluate
    print("\nEvaluating model...")
    results = trainer.evaluate()
    print("\nEvaluation Results:")
    for key, value in results.items():
        print(f"{key}: {value:.4f}")

    # Save model
    print(f"\nSaving model to {output_dir}")
    trainer.save_model(output_dir)
    tokenizer.save_pretrained(output_dir)

    print("\n" + "=" * 50)
    print("Training completed!")
    print("=" * 50)

    return trainer, results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train sentiment analysis model")
    parser.add_argument("--dataset", type=str, help="Path to dataset")
    parser.add_argument("--output", type=str, help="Output directory")
    parser.add_argument("--epochs", type=int, default=5, help="Number of epochs")
    parser.add_argument("--batch-size", type=int, default=16, help="Batch size")
    parser.add_argument("--lr", type=float, default=2e-5, help="Learning rate")

    args = parser.parse_args()

    train_model(
        dataset_path=args.dataset,
        output_dir=args.output,
        num_epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr
    )
