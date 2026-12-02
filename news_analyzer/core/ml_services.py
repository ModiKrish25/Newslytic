# from transformers import pipeline

# # Add to the top of ml_services.py
# sentiment_analyzer = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")

# def analyze_sentiment_of_text(text):
#     """Analyzes sentiment and returns label and score."""
#     result = sentiment_analyzer(text[:512]) # Models have a token limit
#     return result[0] # e.g., {'label': 'POSITIVE', 'score': 0.999}

# # Initialize the pipeline once and reuse it
# classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")

# def classify_article_text(text, categories):
#     """Classifies text into one of the given categories."""
#     result = classifier(text, candidate_labels=categories, multi_label=False)
#     # The result is sorted by score, so the first one is the best match
#     return result['labels'][0]

# core/ml_services.py

# Make sure to run: pip install transformers torch
# For sentencepiece (used by some models): pip install sentencepiece

from transformers import pipeline
import logging

# Set up logging
logger = logging.getLogger(__name__)

# --- Initialize Pipelines (Model Loading) ---
# This is a key optimization: models are loaded into memory once when the server starts,
# not on every function call. This makes them much faster in production.
try:
    # For categorizing articles into predefined topics
    classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")

    # For analyzing sentiment (Positive/Negative)
    sentiment_analyzer = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")

    # For creating concise summaries of long text
    summarizer = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")
except Exception as e:
    logger.error(f"Error initializing Hugging Face pipelines: {e}")
    # Set to None so the application can still run, and tasks can handle the failure gracefully
    classifier = None
    sentiment_analyzer = None
    summarizer = None


def classify_article_text(text: str, categories: list) -> str | None:
    """
    Classifies a given text into one of the provided categories using a zero-shot model.
    """
    if not classifier or not text or not categories:
        return None
    try:
        result = classifier(text, candidate_labels=categories, multi_label=False)
        return result['labels'][0]
    except Exception as e:
        logger.error(f"Error during classification: {e}")
        return None


def analyze_sentiment_of_text(text: str) -> dict | None:
    """
    Analyzes the sentiment of a text and returns the label and score.
    Truncates text to 512 tokens to fit model limits.
    """
    if not sentiment_analyzer or not text:
        return None
    try:
        # Most sentiment models have a 512 token limit
        return sentiment_analyzer(text[:512])[0]
    except Exception as e:
        logger.error(f"Error during sentiment analysis: {e}")
        return None


def summarize_text(text: str, min_length=30, max_length=150) -> str | None:
    """
    Generates a summary for a long piece of text.
    """
    if not summarizer or not text:
        return None
    try:
        summary_result = summarizer(text, max_length=max_length, min_length=min_length, do_sample=False)
        return summary_result[0]['summary_text']
    except Exception as e:
        logger.error(f"Error during summarization: {e}")
        return None