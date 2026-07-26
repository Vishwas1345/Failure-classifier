#!/usr/bin/env python3
import os
import glob
import pickle

def chunk_document(filepath):
    """
    Chunks a markdown document into semantic sections by splitting on paragraphs
    and prepending the current header context to maintain relevance.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
        
    raw_sections = content.split("\n\n")
    chunks = []
    current_header = ""
    filename = os.path.basename(filepath)
    
    for section in raw_sections:
        section = section.strip()
        if not section:
            continue
        
        # Track active header
        if section.startswith("#"):
            current_header = section.split("\n")[0]
            chunks.append({
                "text": section,
                "metadata": {"source": filename, "header": current_header}
            })
        else:
            text = f"{current_header}\n\n{section}" if current_header else section
            chunks.append({
                "text": text,
                "metadata": {"source": filename, "header": current_header}
            })
            
    return chunks

def main():
    kb_dir = os.path.join("rag", "knowledge_base")
    md_files = glob.glob(os.path.join(kb_dir, "*.md"))
    
    if not md_files:
        print(f"No knowledge base documents found in {kb_dir}")
        return
        
    all_chunks = []
    for filepath in md_files:
        chunks = chunk_document(filepath)
        all_chunks.extend(chunks)
        print(f"Loaded {len(chunks)} chunks from {os.path.basename(filepath)}")
        
    print(f"Total chunks loaded: {len(all_chunks)}")
    
    # Try importing ChromaDB
    use_chroma = False
    try:
        import chromadb
        use_chroma = True
    except ImportError:
        print("\n[WARNING] chromadb not found. Falling back to simple TF-IDF similarity store.")
        
    if use_chroma:
        try:
            db_dir = os.path.join("rag", "chroma_db")
            os.makedirs(db_dir, exist_ok=True)
            
            # Initialize persistent client
            client = chromadb.PersistentClient(path=db_dir)
            
            # Reset collection to avoid duplicate ingestion
            try:
                client.delete_collection("test_failures")
            except Exception:
                pass
                
            collection = client.create_collection(name="test_failures")
            
            ids = [f"chunk_{i}" for i in range(len(all_chunks))]
            documents = [chunk["text"] for chunk in all_chunks]
            metadatas = [chunk["metadata"] for chunk in all_chunks]
            
            collection.add(
                ids=ids,
                documents=documents,
                metadatas=metadatas
            )
            print(f"\nSuccessfully ingested {len(all_chunks)} chunks into ChromaDB at {db_dir}")
            return
        except Exception as e:
            print(f"\n[WARNING] ChromaDB ingestion failed: {e}. Falling back to TF-IDF similarity store.")
            use_chroma = False
            
    # Fallback ingestion
    fallback_path = os.path.join("rag", "fallback_store.pkl")
    with open(fallback_path, "wb") as f:
        pickle.dump(all_chunks, f)
    print(f"\nSuccessfully ingested {len(all_chunks)} chunks into fallback store at {fallback_path}")

if __name__ == "__main__":
    main()
