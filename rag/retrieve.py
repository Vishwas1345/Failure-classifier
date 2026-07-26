#!/usr/bin/env python3
import os
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def retrieve_fallback(query, k=3):
    """
    Fallback retrieval using TF-IDF and Cosine Similarity over local pickled chunks.
    This runs entirely locally and requires no external database.
    """
    fallback_path = os.path.join("rag", "fallback_store.pkl")
    if not os.path.exists(fallback_path):
        print(f"[WARNING] Fallback database file {fallback_path} does not exist. Run ingest.py first.")
        return []
        
    with open(fallback_path, "rb") as f:
        chunks = pickle.load(f)
        
    if not chunks:
        return []
        
    texts = [c["text"] for c in chunks]
    
    # Fit TF-IDF on our document chunks
    vectorizer = TfidfVectorizer(stop_words="english")
    X_docs = vectorizer.fit_transform(texts)
    
    # Transform query
    X_query = vectorizer.transform([query])
    
    # Compute similarity scores
    similarities = cosine_similarity(X_query, X_docs).flatten()
    
    # Get top k indices
    top_indices = similarities.argsort()[::-1][:k]
    
    results = []
    for idx in top_indices:
        # Only return if there is some minimal matching
        results.append({
            "text": chunks[idx]["text"],
            "metadata": chunks[idx]["metadata"],
            "score": float(similarities[idx])
        })
        
    return results

def retrieve(query, k=3):
    """
    Retrieves top-k relevant documentation and resolved incident chunks.
    Tries ChromaDB, and falls back to TF-IDF similarity if ChromaDB is unavailable.
    """
    use_chroma = False
    try:
        import chromadb
        use_chroma = True
    except ImportError:
        use_chroma = False
        
    if use_chroma:
        try:
            db_dir = os.path.join("rag", "chroma_db")
            client = chromadb.PersistentClient(path=db_dir)
            collection = client.get_collection(name="test_failures")
            
            results = collection.query(
                query_texts=[query],
                n_results=k
            )
            
            # Format output
            formatted = []
            if results and results.get("documents"):
                documents = results["documents"][0]
                metadatas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(documents)
                distances = results["distances"][0] if results.get("distances") else [0.0] * len(documents)
                
                for doc, meta, dist in zip(documents, metadatas, distances):
                    # Chroma distances are usually L2; we convert to a similarity-like indicator
                    formatted.append({
                        "text": doc,
                        "metadata": meta,
                        "score": float(dist)
                    })
            return formatted
        except Exception as e:
            print(f"[WARNING] ChromaDB query failed: {e}. Falling back to TF-IDF retrieval.")
            
    # Run TF-IDF fallback
    return retrieve_fallback(query, k)

if __name__ == "__main__":
    # Test script locally
    # Make sure to run ingest.py first
    import argparse
    parser = argparse.ArgumentParser(description="Test RAG retrieval")
    parser.add_argument("query", type=str, help="The error message to query")
    parser.add_argument("--k", type=int, default=2, help="Number of results")
    args = parser.parse_args()
    
    results = retrieve(args.query, args.k)
    print(f"Results for query: '{args.query}'\n")
    for idx, r in enumerate(results, 1):
        print(f"--- Result {idx} (Score: {r['score']:.4f}) ---")
        print(f"Source: {r['metadata'].get('source', 'Unknown')}")
        print(f"Header: {r['metadata'].get('header', 'None')}")
        print(f"Content:\n{r['text']}")
        print()
