import re
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler

def clean_text(text):
    """
    Standardizes whitespace and lowercases the input text.
    """
    if not text:
        return ""
    # Normalize whitespaces
    text = re.sub(r'\s+', ' ', text)
    return text.strip().lower()

def build_combined_text(error_message, stack_trace_snippet):
    """
    Combines the error message and stack trace snippet into a single string.
    """
    cleaned_err = clean_text(error_message)
    cleaned_trace = clean_text(stack_trace_snippet)
    return f"{cleaned_err} {cleaned_trace}"

class FeatureExtractor:
    """
    Fits and transforms raw failure records into a feature matrix.
    Combines TF-IDF vectors for test failure logs with scaled retry count & duration features.
    """
    def __init__(self):
        # We limit max_features to 500 to prevent overfitting on our small dataset
        self.vectorizer = TfidfVectorizer(max_features=500, stop_words='english')
        self.scaler = StandardScaler()
        
    def fit(self, records):
        """
        Fits the TF-IDF vectorizer and standard scaler on input records.
        Each record is expected to be a dictionary with keys:
        'error_message', 'stack_trace_snippet', 'retry_count', 'duration_ms'
        """
        texts = [build_combined_text(r['error_message'], r['stack_trace_snippet']) for r in records]
        self.vectorizer.fit(texts)
        
        numeric_features = [[float(r['retry_count']), float(r['duration_ms'])] for r in records]
        self.scaler.fit(numeric_features)
        return self
        
    def transform(self, records):
        """
        Transforms input records using already fitted transformers and stacks them.
        """
        texts = [build_combined_text(r['error_message'], r['stack_trace_snippet']) for r in records]
        X_text = self.vectorizer.transform(texts)
        
        numeric_features = [[float(r['retry_count']), float(r['duration_ms'])] for r in records]
        X_num = self.scaler.transform(numeric_features)
        
        # Combine text features (sparse) and numeric features
        X_combined = sp.hstack([X_text, X_num], format='csr')
        return X_combined
        
    def fit_transform(self, records):
        self.fit(records)
        return self.transform(records)
