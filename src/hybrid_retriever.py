# ========================================
# Claude Code - Hybrid Retriever (v2)
# ========================================
# Function: Hybrid retrieval with BM25 + Qwen + StepCLaw
# ========================================

import sys
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from collections import defaultdict

# Add script directory to path for imports
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir))

from ollama_client import OllamaClient
from intent_classifier import IntentClassifier
from relevance_rater import RelevanceRater
from stepclaw_embed import StepCLawEmbeddingIndex, MockStepCLawEmbedder


@dataclass
class RetrievalResult:
    """Retrieval result with scoring"""
    content: str
    score: float
    metadata: Dict
    source: str  # "bm25", "reranked", or "semantic"
    bm25_score: float = 0.0
    semantic_score: float = 0.0
    relevance_score: int = 0


class HybridRetriever:
    """
    Hybrid retriever combining BM25, StepCLaw semantic search, and Qwen re-ranking.

    Architecture:
    1. Query intent classification (SEARCH/SAVE/SKIP)
    2. BM25 retrieves top-N documents (fast, ~100ms)
    3. StepCLaw semantic search (medium, ~500ms)
    4. Merge and re-rank with Qwen (slower, ~5-8s for top-M)
    5. Return top-K results
    """

    def __init__(self,
                 bm25_index=None,
                 embedding_index: StepCLawEmbeddingIndex = None,
                 ollama_client: OllamaClient = None,
                 rerank_model: str = None,
                 bm25_top_n: int = 50,
                 semantic_top_k: int = 30,
                 rerank_top_m: int = 20,
                 final_top_k: int = 10,
                 bm25_weight: float = 0.3,
                 semantic_weight: float = 0.3,
                 relevance_weight: float = 0.4):
        """
        Initialize hybrid retriever.

        Args:
            bm25_index: BM25Index instance (creates default if None)
            embedding_index: StepCLawEmbeddingIndex instance (creates default if None)
            ollama_client: OllamaClient instance (creates default if None)
            rerank_model: Model name for re-ranking (default: qwen3.5:2b)
            bm25_top_n: Number of documents to retrieve with BM25
            semantic_top_k: Number of documents to retrieve with semantic search
            rerank_top_m: Number of documents to re-rank with Qwen
            final_top_k: Final number of results to return
            bm25_weight: Weight for BM25 score in final ranking
            semantic_weight: Weight for semantic score in final ranking
            relevance_weight: Weight for Qwen relevance score in final ranking
        """
        self.bm25_index = bm25_index
        self.embedding_index = embedding_index
        self.ollama_client = ollama_client or OllamaClient()
        self.intent_classifier = IntentClassifier(self.ollama_client)
        self.relevance_rater = RelevanceRater(self.ollama_client)

        # Use lightweight model for re-ranking
        self.rerank_model = rerank_model or "qwen3.5:2b"

        # Retrieval parameters
        self.bm25_top_n = bm25_top_n
        self.semantic_top_k = semantic_top_k
        self.rerank_top_m = rerank_top_m
        self.final_top_k = final_top_k

        # Scoring weights
        self.bm25_weight = bm25_weight
        self.semantic_weight = semantic_weight
        self.relevance_weight = relevance_weight

    def retrieve(self, query: str) -> List[RetrievalResult]:
        """
        Retrieve documents with hybrid scoring.

        Args:
            query: User query string

        Returns:
            List of RetrievalResult objects sorted by relevance
        """
        # Step 1: Classify intent
        intent = self.intent_classifier.classify(query)

        if intent == "SKIP":
            return []

        if intent == "SAVE":
            return []

        # SEARCH intent - proceed with retrieval
        return self._search(query)

    def _search(self, query: str) -> List[RetrievalResult]:
        """
        Execute hybrid search.

        Args:
            query: User query string

        Returns:
            List of RetrievalResult objects
        """
        bm25_results = []
        semantic_results = []

        # Step 2: BM25 retrieval (fast)
        if self.bm25_index:
            bm25_docs = self.bm25_index.search(query, top_k=self.bm25_top_n)
            for doc, score in bm25_docs:
                bm25_results.append({
                    "content": doc.get("content", ""),
                    "metadata": doc.get("metadata", {}),
                    "source": doc.get("source", "bm25"),
                    "bm25_score": score,
                    "semantic_score": 0.0,
                    "doc_id": doc.get("id", "")
                })

        # Step 3: Semantic retrieval (medium)
        if self.embedding_index:
            semantic_docs = self.embedding_index.search(query, top_k=self.semantic_top_k)
            for doc, score in semantic_docs:
                semantic_results.append({
                    "content": doc.get("text", ""),
                    "metadata": doc.get("metadata", {}),
                    "source": doc.get("source", "semantic"),
                    "bm25_score": 0.0,
                    "semantic_score": score,
                    "doc_id": doc.get("id", "")
                })

        if not bm25_results and not semantic_results:
            return []

        # Step 4: Merge results
        merged = self._merge_results(bm25_results, semantic_results)

        # Step 5: Re-rank with Qwen
        reranked = self._rerank(query, merged)

        # Step 6: Return top-K results
        return reranked[:self.final_top_k]

    def _merge_results(self, bm25_results: List[Dict],
                       semantic_results: List[Dict]) -> List[Dict]:
        """
        Merge BM25 and semantic results.

        Args:
            bm25_results: Results from BM25 search
            semantic_results: Results from semantic search

        Returns:
            Merged list of documents with combined scores
        """
        # Group by doc_id or content
        merged = {}

        # Normalize scores
        bm25_max = max((r["bm25_score"] for r in bm25_results), default=1.0)
        semantic_max = max((r["semantic_score"] for r in semantic_results), default=1.0)

        # Add BM25 results
        for r in bm25_results:
            doc_id = r.get("doc_id") or hash(r["content"])
            merged[doc_id] = {
                **r,
                "bm25_score": r["bm25_score"] / bm25_max if bm25_max > 0 else 0,
                "semantic_score": 0.0
            }

        # Merge/add semantic results
        for r in semantic_results:
            doc_id = r.get("doc_id") or hash(r["content"])
            if doc_id in merged:
                # Merge: add semantic score
                merged[doc_id]["semantic_score"] = r["semantic_score"] / semantic_max if semantic_max > 0 else 0
                merged[doc_id]["source"] = "hybrid"
            else:
                merged[doc_id] = {
                    **r,
                    "semantic_score": r["semantic_score"] / semantic_max if semantic_max > 0 else 0
                }

        return list(merged.values())

    def _rerank(self, query: str, documents: List[Dict]) -> List[RetrievalResult]:
        """
        Re-rank documents using Qwen relevance scoring.

        Args:
            query: User query string
            documents: List of document dictionaries

        Returns:
            List of RetrievalResult objects sorted by combined score
        """
        # Take top-M for re-ranking (by preliminary combined score)
        candidates = sorted(
            documents,
            key=lambda x: x["bm25_score"] * self.bm25_weight + x["semantic_score"] * self.semantic_weight,
            reverse=True
        )[:self.rerank_top_m]

        # Rate each candidate with Qwen
        scored_results = []
        for doc in candidates:
            content = doc.get("content", "")
            relevance_score = self.relevance_rater.rate(query, content)

            # Combined score
            combined_score = (
                doc["bm25_score"] * self.bm25_weight +
                doc["semantic_score"] * self.semantic_weight +
                relevance_score * self.relevance_weight
            )

            scored_results.append(RetrievalResult(
                content=content,
                score=combined_score,
                metadata=doc.get("metadata", {}),
                source=doc.get("source", "unknown"),
                bm25_score=doc["bm25_score"],
                semantic_score=doc["semantic_score"],
                relevance_score=relevance_score
            ))

        # Sort by combined score (descending)
        scored_results.sort(key=lambda x: x.score, reverse=True)

        return scored_results

    def search_with_intent(self, query: str) -> Dict:
        """
        Search with intent information.

        Args:
            query: User query string

        Returns:
            Dictionary with intent, results, and metadata
        """
        intent = self.intent_classifier.classify(query)
        results = self.retrieve(query)

        return {
            "query": query,
            "intent": intent,
            "results": [
                {
                    "content": r.content,
                    "score": r.score,
                    "metadata": r.metadata,
                    "source": r.source,
                    "bm25_score": r.bm25_score,
                    "semantic_score": r.semantic_score,
                    "relevance_score": r.relevance_score
                }
                for r in results
            ],
            "total_results": len(results)
        }


class SimpleHybridRetriever:
    """
    Simplified hybrid retriever for basic use cases.

    Uses only BM25 for retrieval (no re-ranking) when
    speed is more important than accuracy.
    """

    def __init__(self, bm25_index=None):
        """
        Initialize simple retriever.

        Args:
            bm25_index: BM25Index instance
        """
        self.bm25_index = bm25_index

    def retrieve(self, query: str, top_k: int = 10) -> List[Dict]:
        """
        Retrieve documents using BM25 only.

        Args:
            query: User query string
            top_k: Number of results to return

        Returns:
            List of document dictionaries
        """
        if self.bm25_index is None:
            return []

        results = self.bm25_index.search(query, top_k=top_k)
        return [doc for doc, score in results]


class SemanticOnlyRetriever:
    """
    Semantic-only retriever using StepCLaw embeddings.

    Use when semantic similarity is more important than
    keyword matching.
    """

    def __init__(self, embedding_index: StepCLawEmbeddingIndex = None):
        """
        Initialize semantic retriever.

        Args:
            embedding_index: StepCLawEmbeddingIndex instance
        """
        self.embedding_index = embedding_index

    def retrieve(self, query: str, top_k: int = 10) -> List[Dict]:
        """
        Retrieve documents using semantic similarity.

        Args:
            query: User query string
            top_k: Number of results to return

        Returns:
            List of document dictionaries
        """
        if self.embedding_index is None:
            return []

        results = self.embedding_index.search(query, top_k=top_k)
        return [doc for doc, score in results]


if __name__ == "__main__":
    # Test hybrid retriever v2
    print("=" * 40)
    print("  Hybrid Retriever v2 Test")
    print("=" * 40)
    print()

    # Import BM25 index
    try:
        from bm25_index import MemoryBM25Index

        # Initialize BM25 index
        bm25 = MemoryBM25Index()
        print("[PASS] BM25 index initialized")

        # Initialize embedding index with mock embedder
        embedding_index = StepCLawEmbeddingIndex(MockStepCLawEmbedder(dimension=768))

        # Add test documents to both indexes
        test_docs = [
            ("doc1", "Python function definition with def keyword", {"type": "code", "language": "python"}),
            ("doc2", "SQL SELECT query for database", {"type": "code", "language": "sql"}),
            ("doc3", "JavaScript async/await pattern", {"type": "code", "language": "javascript"}),
            ("doc4", "Python class with inheritance", {"type": "code", "language": "python"}),
            ("doc5", "Python data science with pandas and numpy", {"type": "code", "language": "python"}),
        ]

        for doc_id, content, metadata in test_docs:
            bm25.add_document(doc_id, content, metadata)
            embedding_index.add_document(doc_id, content, metadata)

        bm25.save()
        embedding_index.save()
        print(f"[PASS] Added {len(test_docs)} test documents")

        # Create hybrid retriever
        retriever = HybridRetriever(
            bm25_index=bm25,
            embedding_index=embedding_index,
            bm25_top_n=10,
            semantic_top_k=10,
            rerank_top_m=5,
            final_top_k=5
        )
        print("[PASS] HybridRetriever created")

        # Test search
        print()
        print("Testing hybrid search:")
        print("-" * 40)

        test_query = "Python programming"
        print(f"Query: '{test_query}'")

        result = retriever.search_with_intent(test_query)
        print(f"Intent: {result['intent']}")
        print(f"Results: {result['total_results']}")

        for i, r in enumerate(result['results'], 1):
            print(f"  {i}. [{r['source']}] score={r['score']:.4f}")
            print(f"     BM25={r['bm25_score']:.4f}, Semantic={r['semantic_score']:.4f}, Relevance={r['relevance_score']}")
            print(f"     {r['content'][:50]}...")

        print()
        print("=" * 40)
        print("  Hybrid Retriever v2 Test Completed!")
        print("=" * 40)

    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
