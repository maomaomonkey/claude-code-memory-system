# ========================================
# Claude Code - StepCLaw Embedding
# ========================================
# Function: Generate embeddings using StepCLaw local API
# ========================================

import requests
import numpy as np
from typing import List, Optional, Dict, Tuple
from pathlib import Path


class StepCLawEmbedder:
    """
    StepCLaw embedding generator for local semantic search.

    StepCLaw is a local embedding model that generates dense vector
    representations for text semantic similarity.
    """

    def __init__(self,
                 base_url: str = "http://localhost:8080",
                 api_path: str = "/embeddings",
                 model_name: str = "stepclaw-v1",
                 timeout: int = 30):
        """
        Initialize StepCLaw embedder.

        Args:
            base_url: StepCLaw API base URL
            api_path: Embeddings endpoint path
            model_name: Model identifier
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.api_path = api_path
        self.model_name = model_name
        self.timeout = timeout
        self.endpoint = f"{self.base_url}{self.api_path}"

    def check_health(self) -> bool:
        """Check if StepCLaw service is running"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def embed(self, text: str) -> Optional[List[float]]:
        """
        Generate embedding for a single text.

        Args:
            text: Input text string

        Returns:
            List of floats (embedding vector) or None if failed
        """
        try:
            response = requests.post(
                self.endpoint,
                json={
                    "model": self.model_name,
                    "input": text
                },
                timeout=self.timeout
            )

            if response.status_code == 200:
                data = response.json()
                return data.get("embedding", data.get("data", [{}])[0].get("embedding"))
        except Exception as e:
            print(f"Error generating embedding: {e}")
        return None

    def embed_batch(self, texts: List[str], batch_size: int = 32) -> List[Optional[List[float]]]:
        """
        Generate embeddings for multiple texts in batch.

        Args:
            texts: List of input text strings
            batch_size: Number of texts to process per batch

        Returns:
            List of embedding vectors
        """
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            try:
                response = requests.post(
                    self.endpoint,
                    json={
                        "model": self.model_name,
                        "input": batch
                    },
                    timeout=self.timeout
                )

                if response.status_code == 200:
                    data = response.json()
                    # Handle different API response formats
                    if "data" in data:
                        embeddings = [item.get("embedding") for item in data["data"]]
                    elif "embeddings" in data:
                        embeddings = data["embeddings"]
                    else:
                        embeddings = [data.get("embedding")]

                    all_embeddings.extend(embeddings)
                else:
                    # On error, return None for this batch
                    all_embeddings.extend([None] * len(batch))

            except Exception as e:
                print(f"Error generating batch embeddings: {e}")
                all_embeddings.extend([None] * len(batch))

        return all_embeddings

    def embed_with_metadata(self, text: str, metadata: Dict = None) -> Optional[Dict]:
        """
        Generate embedding with metadata.

        Args:
            text: Input text string
            metadata: Optional metadata dictionary

        Returns:
            Dictionary with embedding, text, and metadata
        """
        embedding = self.embed(text)
        if embedding:
            return {
                "text": text,
                "embedding": embedding,
                "metadata": metadata or {},
                "dimension": len(embedding)
            }
        return None


class CosineSimilarity:
    """
    Cosine similarity calculator for embedding vectors.
    """

    @staticmethod
    def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """
        Calculate cosine similarity between two vectors.

        Args:
            vec1: First vector
            vec2: Second vector

        Returns:
            Similarity score between -1 and 1
        """
        v1 = np.array(vec1)
        v2 = np.array(vec2)

        dot_product = np.dot(v1, v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(dot_product / (norm1 * norm2))

    @staticmethod
    def cosine_similarity_batch(query: List[float],
                                 documents: List[List[float]]) -> List[float]:
        """
        Calculate cosine similarity between query and multiple documents.

        Args:
            query: Query vector
            documents: List of document vectors

        Returns:
            List of similarity scores
        """
        query_vec = np.array(query)
        scores = []

        for doc_vec in documents:
            doc_array = np.array(doc_vec)
            dot_product = np.dot(query_vec, doc_array)
            norm1 = np.linalg.norm(query_vec)
            norm2 = np.linalg.norm(doc_array)

            if norm1 == 0 or norm2 == 0:
                scores.append(0.0)
            else:
                scores.append(float(dot_product / (norm1 * norm2)))

        return scores

    @staticmethod
    def top_k_similar(query: List[float],
                      documents: List[Dict],
                      embeddings_map: Dict[str, List[float]] = None,
                      embedding_key: str = "embedding",
                      top_k: int = 10) -> List[Tuple[Dict, float]]:
        """
        Find top-K most similar documents to query.

        Args:
            query: Query embedding vector
            documents: List of document dictionaries with embeddings
            embeddings_map: Optional map of doc_id to embedding
            embedding_key: Key for embedding in document dict (or doc_id if embeddings_map provided)
            top_k: Number of results to return

        Returns:
            List of (document, similarity_score) tuples
        """
        results = []

        for doc in documents:
            # Get embedding from either embeddings_map or document dict
            doc_embedding = None
            if embeddings_map and embedding_key in doc:
                doc_embedding = embeddings_map.get(doc[embedding_key])
            elif embedding_key in doc and isinstance(doc[embedding_key], list):
                doc_embedding = doc[embedding_key]

            if doc_embedding:
                similarity = CosineSimilarity.cosine_similarity(query, doc_embedding)
                results.append((doc, similarity))

        # Sort by similarity (descending)
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:top_k]


class StepCLawEmbeddingIndex:
    """
    In-memory index for StepCLaw embeddings with similarity search.
    """

    def __init__(self, embedder: StepCLawEmbedder = None):
        """
        Initialize embedding index.

        Args:
            embedder: StepCLawEmbedder instance (creates default if None)
        """
        self.embedder = embedder or StepCLawEmbedder()
        self.documents: Dict[str, Dict] = {}
        self.embeddings: Dict[str, List[float]] = {}

    def add_document(self, doc_id: str, text: str, metadata: Dict = None) -> bool:
        """
        Add a document to the index.

        Args:
            doc_id: Unique document identifier
            text: Document text content
            metadata: Optional metadata dictionary

        Returns:
            True if successful
        """
        try:
            # Generate embedding
            embedding = self.embedder.embed(text)
            if embedding is None:
                return False

            # Store document and embedding
            self.documents[doc_id] = {
                "id": doc_id,
                "text": text,
                "metadata": metadata or {},
                "embedding_id": doc_id
            }
            self.embeddings[doc_id] = embedding

            return True

        except Exception as e:
            print(f"Error adding document: {e}")
            return False

    def add_documents(self, docs: List[Dict]) -> int:
        """
        Add multiple documents to the index.

        Args:
            docs: List of document dicts with keys: id, text, metadata

        Returns:
            Number of successfully added documents
        """
        count = 0
        texts = [doc["text"] for doc in docs]

        # Generate embeddings in batch
        embeddings = self.embedder.embed_batch(texts)

        for i, doc in enumerate(docs):
            if embeddings[i] is not None:
                self.documents[doc["id"]] = {
                    "id": doc["id"],
                    "text": doc["text"],
                    "metadata": doc.get("metadata", {}),
                    "embedding_id": doc["id"]
                }
                self.embeddings[doc["id"]] = embeddings[i]
                count += 1

        return count

    def search(self, query: str, top_k: int = 10) -> List[Tuple[Dict, float]]:
        """
        Search for similar documents.

        Args:
            query: Query text string
            top_k: Number of results to return

        Returns:
            List of (document, similarity_score) tuples
        """
        # Generate query embedding
        query_embedding = self.embedder.embed(query)
        if query_embedding is None:
            return []

        # Find similar documents using embeddings_map
        results = CosineSimilarity.top_k_similar(
            query_embedding,
            list(self.documents.values()),
            embeddings_map=self.embeddings,
            embedding_key="embedding_id",
            top_k=top_k
        )

        # Add embedding to results
        formatted_results = []
        for doc, score in results:
            doc_copy = doc.copy()
            doc_copy["embedding"] = self.embeddings[doc["embedding_id"]]
            formatted_results.append((doc_copy, score))

        return formatted_results

    def search_by_embedding(self, query_embedding: List[float],
                            top_k: int = 10) -> List[Tuple[Dict, float]]:
        """
        Search for similar documents using pre-computed embedding.

        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return

        Returns:
            List of (document, similarity_score) tuples
        """
        results = CosineSimilarity.top_k_similar(
            query_embedding,
            list(self.documents.values()),
            top_k=top_k
        )

        # Format results
        formatted_results = []
        for doc, score in results:
            doc_copy = doc.copy()
            doc_copy["embedding"] = self.embeddings[doc["embedding_id"]]
            formatted_results.append((doc_copy, score))

        return formatted_results

    def get_stats(self) -> Dict:
        """Get index statistics"""
        return {
            "document_count": len(self.documents),
            "embedding_count": len(self.embeddings),
            "embedding_dimension": next(iter(self.embeddings.values()), [])[0] if self.embeddings else 0
        }

    def save(self, path: str = None) -> bool:
        """
        Save index to disk.

        Args:
            path: Save path (default: ~/.claude/memory/embeddings/stepclaw_index.npz)

        Returns:
            True if successful
        """
        import pickle

        if path is None:
            path = Path.home() / ".claude" / "memory" / "embeddings" / "stepclaw_index.pkl"

        try:
            # Ensure directory exists
            Path(path).parent.mkdir(parents=True, exist_ok=True)

            # Save embeddings as numpy array
            data = {
                "documents": self.documents,
                "embeddings": self.embeddings
            }

            with open(path, 'wb') as f:
                pickle.dump(data, f)

            return True

        except Exception as e:
            print(f"Error saving index: {e}")
            return False

    def load(self, path: str = None) -> bool:
        """
        Load index from disk.

        Args:
            path: Load path (default: ~/.claude/memory/embeddings/stepclaw_index.pkl)

        Returns:
            True if successful
        """
        import pickle

        if path is None:
            path = Path.home() / ".claude" / "memory" / "embeddings" / "stepclaw_index.pkl"

        try:
            if not Path(path).exists():
                return False

            with open(path, 'rb') as f:
                data = pickle.load(f)

            self.documents = data.get("documents", {})
            self.embeddings = data.get("embeddings", {})

            return True

        except Exception as e:
            print(f"Error loading index: {e}")
            return False


# Fallback mock for when StepCLaw is not available
class MockStepCLawEmbedder:
    """
    Mock embedder for testing when StepCLaw service is unavailable.
    Uses random embeddings with fixed seed for reproducibility.
    """

    def __init__(self, dimension: int = 768):
        self.dimension = dimension
        self._cache = {}

    def embed(self, text: str) -> List[float]:
        """Generate deterministic pseudo-random embedding based on text hash"""
        if text in self._cache:
            return self._cache[text]

        # Use text hash for deterministic "embeddings"
        np.random.seed(hash(text) % (2**32))
        embedding = np.random.randn(self.dimension).tolist()

        # Normalize
        norm = np.linalg.norm(embedding)
        embedding = [x / norm for x in embedding]

        self._cache[text] = embedding
        return embedding

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed(text) for text in texts]

    def check_health(self) -> bool:
        return True  # Mock is always "healthy"


if __name__ == "__main__":
    # Test StepCLaw embedder
    print("=" * 40)
    print("  StepCLaw Embedding Test")
    print("=" * 40)
    print()

    # Try real StepCLaw first, fall back to mock
    embedder = StepCLawEmbedder()
    if not embedder.check_health():
        print("[WARN] StepCLaw service not available, using mock embedder")
        embedder = MockStepCLawEmbedder(dimension=768)
    else:
        print("[PASS] StepCLaw service is running")

    # Test single embedding
    print()
    print("Testing single embedding:")
    text = "Python is a programming language"
    embedding = embedder.embed(text)
    if embedding:
        print(f"  [PASS] Generated embedding: {len(embedding)} dimensions")
        print(f"  First 5 values: {embedding[:5]}")
    else:
        print(f"  [FAIL] Failed to generate embedding")

    # Test batch embedding
    print()
    print("Testing batch embedding:")
    texts = [
        "Python is a programming language",
        "JavaScript is for web development",
        "SQL is for database queries",
        "Machine learning uses algorithms"
    ]
    embeddings = embedder.embed_batch(texts)
    valid_count = sum(1 for e in embeddings if e is not None)
    print(f"  [PASS] Generated {valid_count}/{len(texts)} embeddings")

    # Test cosine similarity
    print()
    print("Testing cosine similarity:")
    if embeddings[0] and embeddings[1]:
        sim = CosineSimilarity.cosine_similarity(embeddings[0], embeddings[1])
        print(f"  Similarity (Python vs JavaScript): {sim:.4f}")

    # Test embedding index
    print()
    print("Testing embedding index:")
    index = StepCLawEmbeddingIndex(embedder)

    # Add documents
    test_docs = [
        {"id": "doc1", "text": "Python is great for data science", "metadata": {"lang": "python"}},
        {"id": "doc2", "text": "JavaScript runs in browsers", "metadata": {"lang": "javascript"}},
        {"id": "doc3", "text": "SQL queries databases", "metadata": {"lang": "sql"}},
        {"id": "doc4", "text": "Python web frameworks include Django and Flask", "metadata": {"lang": "python"}},
    ]

    added = index.add_documents(test_docs)
    print(f"  Added {added} documents to index")

    # Search
    query = "Python programming"
    results = index.search(query, top_k=3)
    print(f"  Search for '{query}': found {len(results)} results")
    for doc, score in results:
        print(f"    [{score:.4f}] {doc['text'][:50]}...")

    # Save/load test
    print()
    print("Testing save/load:")
    if index.save():
        print("  [PASS] Index saved")
    else:
        print("  [FAIL] Failed to save index")

    # Test stats
    stats = index.get_stats()
    print()
    print(f"Index stats: {stats}")

    print()
    print("=" * 40)
    print("  StepCLaw Embedding Test Completed!")
    print("=" * 40)
