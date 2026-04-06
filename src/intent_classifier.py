# ========================================
# Claude Code - Intent Classifier
# ========================================
# Function: Classify user query intent for memory operations
# ========================================

from typing import Optional
from ollama_client import OllamaClient


# Pre-built intent classification prompt
INTENT_CLASSIFICATION_PROMPT = """
Classify the user request into one of these categories:
- SEARCH: User wants to search/retrieve information from memory (looking for something)
- SAVE: User wants to save/store something to memory (remembering something)
- SKIP: No memory operation needed (general question or task)

Key patterns:
- SEARCH: Contains words like "怎么", "如何", "之前的", "看看", "查找", "find", "look for", "show me"
- SAVE: Contains words like "记住", "保存", "store", "remember this", "add to memory"
- SKIP: General questions, code requests, task requests without memory context

Examples (Chinese):
"昨天的代码怎么写的" -> SEARCH
"记住这个配置方法" -> SAVE
"写一个快速排序函数" -> SKIP
"帮我看看之前的决策" -> SEARCH
"保存这个架构设计" -> SAVE
"今天的天气如何" -> SKIP
"Python 函数" -> SEARCH (looking for Python function examples)
"怎么写 Python 函数" -> SKIP (general coding question)

Examples (English):
"how did I implement this yesterday" -> SEARCH
"remember this configuration" -> SAVE
"write a quicksort function" -> SKIP
"show me the previous decision" -> SEARCH
"Python function examples" -> SEARCH (looking for examples)

Request: {query}
Category:
"""


class IntentClassifier:
    """Intent classifier for memory operations using Ollama"""

    def __init__(self, client: OllamaClient = None, model: str = None):
        """
        Initialize intent classifier.

        Args:
            client: OllamaClient instance (creates default if None)
            model: Model name for classification (uses client default if None)
        """
        if client is None:
            client = OllamaClient()
        self.client = client
        self.model = model or client.default_model

    def classify(self, query: str) -> str:
        """
        Classify query intent.

        Args:
            query: User query string

        Returns:
            Intent category: "SEARCH", "SAVE", or "SKIP"
        """
        prompt = INTENT_CLASSIFICATION_PROMPT.format(query=query)
        response = self.client.generate(prompt, model=self.model)

        # Parse response
        response = response.strip().upper()
        if "SEARCH" in response:
            return "SEARCH"
        elif "SAVE" in response:
            return "SAVE"
        else:
            return "SKIP"

    def classify_batch(self, queries: list) -> dict:
        """
        Classify multiple queries in batch.

        Args:
            queries: List of query strings

        Returns:
            Dictionary mapping queries to intents
        """
        results = {}
        for query in queries:
            results[query] = self.classify(query)
        return results


class IntentClassifierWithCache:
    """Intent classifier with LRU cache for repeated queries"""

    def __init__(self, client: OllamaClient = None, model: str = None, cache_size: int = 100):
        if client is None:
            client = OllamaClient()
        self.client = client
        self.model = model or client.default_model
        self.cache_size = cache_size
        self._cache = {}  # Simple LRU cache

    def classify(self, query: str) -> str:
        """Classify query intent with caching"""
        # Check cache first
        if query in self._cache:
            return self._cache[query]

        # Classify
        intent = IntentClassifier(self.client, self.model).classify(query)

        # Update cache (simple LRU)
        if len(self._cache) >= self.cache_size:
            # Remove oldest entry
            oldest_key = next(iter(self._cache))
            del self._cache[oldest_key]

        self._cache[query] = intent
        return intent

    def clear_cache(self):
        """Clear the cache"""
        self._cache = {}


if __name__ == "__main__":
    # Test intent classifier
    print("=" * 40)
    print("  Intent Classifier Test")
    print("=" * 40)
    print()

    classifier = IntentClassifier()

    # Test queries
    test_queries = [
        "昨天的代码怎么写的",
        "记住这个配置",
        "写个函数",
        "之前的架构决策是什么",
        "保存这个 API 设计",
        "今天天气不错",
        "帮我看看之前的记忆",
        "如何安装这个依赖",
    ]

    print("Testing intent classification:")
    print("-" * 40)
    for query in test_queries:
        intent = classifier.classify(query)
        print(f"  '{query}' -> {intent}")

    print()
    print("=" * 40)
    print("  Intent Classifier Test Completed!")
    print("=" * 40)
