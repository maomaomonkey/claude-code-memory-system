# ========================================
# Claude Code - Relevance Rater
# ========================================
# Function: Rate document relevance to query using Ollama
# ========================================

from typing import List, Tuple, Optional
from ollama_client import OllamaClient


# Pre-built relevance rating prompt
RELEVANCE_RATING_PROMPT = """
Rate the relevance of this document to the query.
Output only 0 (not relevant) or 1 (relevant).
Do not include any explanation or additional text.

Query: {query}
Document: {doc}
Relevance:
"""


class RelevanceRater:
    """Relevance rater for document scoring using Ollama"""

    def __init__(self, client: OllamaClient = None, model: str = None):
        """
        Initialize relevance rater.

        Args:
            client: OllamaClient instance (creates default if None)
            model: Model name for rating (uses client default if None)
        """
        if client is None:
            client = OllamaClient()
        self.client = client
        self.model = model or client.default_model
        self.max_doc_length = 500  # Truncate long documents

    def rate(self, query: str, document: str) -> int:
        """
        Rate document relevance (0 or 1).

        Args:
            query: User query string
            document: Document content to rate

        Returns:
            0 (not relevant) or 1 (relevant)
        """
        # Truncate long documents
        if len(document) > self.max_doc_length:
            document = document[:self.max_doc_length] + "..."

        prompt = RELEVANCE_RATING_PROMPT.format(query=query, doc=document)
        response = self.client.generate(prompt, model=self.model)

        # Parse response
        response = response.strip()
        if "1" in response and "0" not in response:
            return 1
        elif "0" in response:
            return 0
        else:
            # Default to 0 if unclear
            return 0

    def rate_batch(self, query: str, documents: List[str]) -> List[int]:
        """
        Rate multiple documents in batch.

        Args:
            query: User query string
            documents: List of document contents to rate

        Returns:
            List of relevance scores (0 or 1)
        """
        results = []
        for doc in documents:
            results.append(self.rate(query, doc))
        return results

    def rate_with_scores(self, query: str, documents: List[str]) -> List[Tuple[str, int]]:
        """
        Rate documents and return with scores.

        Args:
            query: User query string
            documents: List of document contents to rate

        Returns:
            List of (document, score) tuples
        """
        results = []
        for doc in documents:
            score = self.rate(query, doc)
            results.append((doc, score))
        return results

    def filter_relevant(self, query: str, documents: List[str]) -> List[str]:
        """
        Filter to only relevant documents.

        Args:
            query: User query string
            documents: List of document contents to filter

        Returns:
            List of relevant documents (score >= 1)
        """
        results = []
        for doc in documents:
            if self.rate(query, doc) >= 1:
                results.append(doc)
        return results


class RelevanceRaterWithThreshold:
    """Relevance rater with configurable threshold"""

    def __init__(self, client: OllamaClient = None, model: str = None, threshold: float = 0.5):
        if client is None:
            client = OllamaClient()
        self.client = client
        self.model = model or client.default_model
        self.threshold = threshold
        self.max_doc_length = 500

    def _parse_confidence(self, response: str) -> float:
        """Parse confidence score from response"""
        response = response.strip().lower()
        if "1" in response and "0" not in response:
            return 1.0
        elif "0" in response and "1" not in response:
            return 0.0
        elif "relevant" in response and "not" not in response:
            return 1.0
        elif "not relevant" in response:
            return 0.0
        else:
            return 0.5  # Unclear

    def rate(self, query: str, document: str) -> float:
        """
        Rate document relevance with confidence score.

        Args:
            query: User query string
            document: Document content to rate

        Returns:
            Confidence score between 0.0 and 1.0
        """
        # Truncate long documents
        if len(document) > self.max_doc_length:
            document = document[:self.max_doc_length] + "..."

        prompt = RELEVANCE_RATING_PROMPT.format(query=query, doc=document)
        response = self.client.generate(prompt, model=self.model)

        return self._parse_confidence(response)

    def is_relevant(self, query: str, document: str) -> bool:
        """
        Check if document is relevant based on threshold.

        Args:
            query: User query string
            document: Document content to check

        Returns:
            True if document relevance >= threshold
        """
        return self.rate(query, document) >= self.threshold

    def filter_by_threshold(self, query: str, documents: List[str]) -> List[str]:
        """
        Filter documents by relevance threshold.

        Args:
            query: User query string
            documents: List of document contents to filter

        Returns:
            List of documents above threshold
        """
        results = []
        for doc in documents:
            if self.is_relevant(query, doc):
                results.append(doc)
        return results


if __name__ == "__main__":
    # Test relevance rater
    print("=" * 40)
    print("  Relevance Rater Test")
    print("=" * 40)
    print()

    rater = RelevanceRater()

    # Test queries and documents
    test_cases = [
        {
            "query": "Python 函数定义",
            "documents": [
                "def hello(): pass  # Python function definition",
                "SELECT * FROM users  # SQL query",
                "function add(a, b) { return a + b; }  // JavaScript",
                "class Calculator { public int add(int a, int b) { return a + b; } }  // Java",
            ]
        },
        {
            "query": "数据库连接配置",
            "documents": [
                "DATABASE_URL=postgresql://user:pass@localhost/db",
                "import React from 'react'",
                "const db = require('mongoose').connect('mongodb://localhost')",
                "redis-cli ping",
            ]
        },
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"Test Case {i}:")
        print(f"  Query: '{test_case['query']}'")
        print("  Documents:")
        for doc in test_case["documents"]:
            score = rater.rate(test_case["query"], doc)
            marker = "Y" if score >= 1 else "N"
            print(f"    [{marker}] {score} - {doc[:50]}...")
        print()

    print("=" * 40)
    print("  Relevance Rater Test Completed!")
    print("=" * 40)
