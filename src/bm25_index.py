# ========================================
# Claude Code - BM25 Index
# ========================================
# Function: BM25 keyword retrieval
# ========================================

import json
import pickle
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from rank_bm25 import BM25Okapi


class BM25Index:
    """BM25 keyword retrieval index"""

    def __init__(self, index_path: str = None):
        if index_path is None:
            index_path = Path.home() / ".claude" / "memory" / "indexes"
        self.index_path = Path(index_path)
        self.index_path.mkdir(parents=True, exist_ok=True)

        self.bm25: Optional[BM25Okapi] = None
        self.documents: List[Dict] = []
        self.tokenized_corpus: List[List[str]] = []
        self.index_file = self.index_path / "bm25_index.pkl"
        self.doc_file = self.index_path / "bm25_docs.json"

    def tokenize(self, text: str) -> List[str]:
        """Simple tokenizer"""
        # Convert to lowercase and split on non-alphanumeric
        import re
        tokens = re.findall(r'\b\w+\b', text.lower())
        return tokens

    def add_document(self, doc_id: str, content: str, metadata: Dict = None) -> bool:
        """Add a document to the index"""
        doc = {
            "id": doc_id,
            "content": content,
            "metadata": metadata or {}
        }
        self.documents.append(doc)

        # Tokenize and add to corpus
        tokens = self.tokenize(content)
        self.tokenized_corpus.append(tokens)

        # Rebuild BM25 index
        self._rebuild_index()
        return True

    def add_documents(self, docs: List[Dict]) -> bool:
        """Add multiple documents"""
        for doc in docs:
            self.documents.append({
                "id": doc.get("id", f"doc_{len(self.documents)}"),
                "content": doc.get("content", ""),
                "metadata": doc.get("metadata", {})
            })
            tokens = self.tokenize(doc.get("content", ""))
            self.tokenized_corpus.append(tokens)

        self._rebuild_index()
        return True

    def _rebuild_index(self):
        """Rebuild BM25 index"""
        if self.tokenized_corpus:
            self.bm25 = BM25Okapi(self.tokenized_corpus)

    def search(self, query: str, top_k: int = 10) -> List[Tuple[Dict, float]]:
        """Search for documents"""
        if self.bm25 is None or not self.documents:
            return []

        # Tokenize query
        query_tokens = self.tokenize(query)

        # Get BM25 scores
        scores = self.bm25.get_scores(query_tokens)

        # Get top-k results
        results = []
        for i, score in enumerate(scores):
            if score > 0:
                results.append((self.documents[i], score))

        # Sort by score descending
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:top_k]

    def search_with_filter(self, query: str, filter_fn: callable, top_k: int = 10) -> List[Tuple[Dict, float]]:
        """Search with filter function"""
        results = self.search(query, top_k=top_k * 5)  # Get more for filtering

        # Apply filter
        filtered = [(doc, score) for doc, score in results if filter_fn(doc)]

        return filtered[:top_k]

    def get_document(self, doc_id: str) -> Optional[Dict]:
        """Get a document by ID"""
        for doc in self.documents:
            if doc["id"] == doc_id:
                return doc
        return None

    def remove_document(self, doc_id: str) -> bool:
        """Remove a document"""
        for i, doc in enumerate(self.documents):
            if doc["id"] == doc_id:
                self.documents.pop(i)
                self.tokenized_corpus.pop(i)
                self._rebuild_index()
                return True
        return False

    def save(self) -> bool:
        """Save index to disk"""
        try:
            # Save BM25 index
            if self.bm25:
                with open(self.index_file, 'wb') as f:
                    pickle.dump(self.bm25, f)

            # Save documents
            with open(self.doc_file, 'w', encoding='utf-8') as f:
                json.dump(self.documents, f, ensure_ascii=False, indent=2)

            return True
        except Exception as e:
            print(f"Error saving index: {e}")
            return False

    def load(self) -> bool:
        """Load index from disk"""
        try:
            if not self.index_file.exists() or not self.doc_file.exists():
                return False

            # Load BM25 index
            with open(self.index_file, 'rb') as f:
                self.bm25 = pickle.load(f)

            # Load documents
            with open(self.doc_file, 'r', encoding='utf-8') as f:
                self.documents = json.load(f)

            # Rebuild tokenized corpus
            self.tokenized_corpus = [
                self.tokenize(doc["content"]) for doc in self.documents
            ]

            return True
        except Exception as e:
            print(f"Error loading index: {e}")
            return False

    def clear(self):
        """Clear all documents"""
        self.documents = []
        self.tokenized_corpus = []
        self.bm25 = None

    def get_stats(self) -> Dict:
        """Get index statistics"""
        return {
            "document_count": len(self.documents),
            "index_exists": self.bm25 is not None,
            "index_file_exists": self.index_file.exists(),
            "doc_file_exists": self.doc_file.exists()
        }


class MemoryBM25Index(BM25Index):
    """BM25 index specialized for memory retrieval"""

    def __init__(self, memory_path: str = None):
        if memory_path is None:
            memory_path = Path.home() / ".claude" / "memory"
        self.memory_path = Path(memory_path)

        super().__init__(self.memory_path / "indexes")

        # Separate indexes for different memory layers
        self.working_index = BM25Index(self.memory_path / "indexes" / "working")
        self.project_index = BM25Index(self.memory_path / "indexes" / "project")
        self.domain_index = BM25Index(self.memory_path / "indexes" / "domain")

    def index_memory(self, layer: str, documents: List[Dict]) -> bool:
        """Index a memory layer"""
        if layer == "working":
            return self.working_index.add_documents(documents)
        elif layer == "project":
            return self.project_index.add_documents(documents)
        elif layer == "domain":
            return self.domain_index.add_documents(documents)
        else:
            return self.add_documents(documents)

    def search_layer(self, layer: str, query: str, top_k: int = 10) -> List[Tuple[Dict, float]]:
        """Search a specific memory layer"""
        if layer == "working":
            return self.working_index.search(query, top_k)
        elif layer == "project":
            return self.project_index.search(query, top_k)
        elif layer == "domain":
            return self.domain_index.search(query, top_k)
        else:
            return self.search(query, top_k)

    def search_all(self, query: str, top_k: int = 10) -> List[Tuple[Dict, float, str]]:
        """Search all memory layers"""
        results = []

        # Search each layer
        for layer in ["working", "project", "domain"]:
            layer_results = self.search_layer(layer, query, top_k=top_k)
            for doc, score in layer_results:
                results.append((doc, score, layer))

        # Sort by score
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:top_k]

    def save_all(self) -> bool:
        """Save all indexes"""
        self.working_index.save()
        self.project_index.save()
        self.domain_index.save()
        return self.save()

    def load_all(self) -> bool:
        """Load all indexes"""
        self.working_index.load()
        self.project_index.load()
        self.domain_index.load()
        return self.load()


if __name__ == "__main__":
    # Test basic functionality
    index = BM25Index()

    # Add test documents
    index.add_document("doc1", "Python is a programming language for data science")
    index.add_document("doc2", "JavaScript is used for web development")
    index.add_document("doc3", "Machine learning uses Python and mathematics")
    index.add_document("doc4", "Deep learning is a subset of machine learning")

    # Test search
    results = index.search("Python programming", top_k=3)
    print("Search results for 'Python programming':")
    for doc, score in results:
        print(f"  [{doc['id']}] Score: {score:.4f} - {doc['content'][:50]}...")

    # Test save/load
    index.save()
    print(f"\nIndex saved: {index.index_file.exists()}")

    # Load and test again
    new_index = BM25Index()
    new_index.load()
    results = new_index.search("Python programming", top_k=3)
    print(f"\nLoaded index results: {len(results)} documents")

    # Test stats
    stats = index.get_stats()
    print(f"\nIndex stats: {stats}")

    print("\nBM25Index test completed successfully!")
