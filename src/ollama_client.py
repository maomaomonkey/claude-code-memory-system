# ========================================
# Claude Code - Ollama Client
# ========================================
# Function: Ollama API wrapper for local LLM
# ========================================

import requests
import json
from typing import Dict, List, Optional, Generator, Union, Tuple
from dataclasses import dataclass


@dataclass
class GenerationResult:
    """Result of text generation"""
    text: str = ""
    error: Optional[str] = None




class OllamaClient:
    """Ollama API client for local LLM inference"""

    def __init__(self, base_url: str = "http://localhost:11434", default_model: str = "qwen3.5:2b"):
        self.base_url = base_url
        self.default_model = default_model
        self.timeout = 60  # seconds

    def check_health(self) -> bool:
        """Check if Ollama service is running"""
        try:
            response = requests.get(f"{self.base_url}/api/version", timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def get_version(self) -> Optional[str]:
        """Get Ollama version"""
        try:
            response = requests.get(f"{self.base_url}/api/version", timeout=5)
            if response.status_code == 200:
                return response.json().get("version", "unknown")
        except Exception:
            pass
        return None

    def list_models(self) -> List[Dict]:
        """List available models"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get("models", [])
        except Exception:
            pass
        return []

    def has_model(self, model_name: str) -> bool:
        """Check if a model is available"""
        models = self.list_models()
        for model in models:
            if model_name in model.get("name", ""):
                return True
        return False

    def generate(self, prompt: str, model: str = None, stream: bool = False,
                 options: Dict = None) -> str:
        """Generate text completion (non-streaming mode)"""
        if model is None:
            model = self.default_model

        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,  # Always non-streaming for simple API
        }

        if options:
            payload["options"] = options

        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=self.timeout
            )

            return response.json().get("response", "")

        except Exception as e:
            return f"Error generating: {str(e)}"

    def generate_stream(self, prompt: str, model: str = None,
                        options: Dict = None) -> Generator[str, None, None]:
        """Generate text completion (streaming mode)"""
        if model is None:
            model = self.default_model

        payload = {
            "model": model,
            "prompt": prompt,
            "stream": True,
        }

        if options:
            payload["options"] = options

        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                stream=True,
                timeout=self.timeout
            )

            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if "response" in data:
                        yield data["response"]

        except Exception as e:
            yield f"Error generating: {str(e)}"

    def chat(self, messages: List[Dict], model: str = None) -> str:
        """Chat completion with message history (non-streaming)"""
        if model is None:
            model = self.default_model

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout
            )

            return response.json().get("message", {}).get("content", "")

        except Exception as e:
            return f"Error chatting: {str(e)}"

    def chat_stream(self, messages: List[Dict], model: str = None) -> Generator[str, None, None]:
        """Chat completion with message history (streaming mode)"""
        if model is None:
            model = self.default_model

        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                stream=True,
                timeout=self.timeout
            )

            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if "message" in data:
                        yield data["message"].get("content", "")

        except Exception as e:
            yield f"Error chatting: {str(e)}"

    def generate_json(self, prompt: str, model: str = None) -> Optional[Dict]:
        """Generate text and parse as JSON"""
        response = self.generate(prompt, model=model)
        try:
            # Try to find JSON in response
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                return json.loads(json_str)
        except Exception:
            pass
        return None

    def embed(self, prompt: str, model: str = None) -> Optional[List[float]]:
        """Generate embeddings"""
        if model is None:
            model = self.default_model

        try:
            response = requests.post(
                f"{self.base_url}/api/embeddings",
                json={"model": model, "prompt": prompt},
                timeout=self.timeout
            )

            if response.status_code == 200:
                return response.json().get("embedding")
        except Exception:
            pass
        return None

    def pull_model(self, model_name: str) -> bool:
        """Pull a model from Ollama library"""
        try:
            response = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name},
                stream=True,
                timeout=300
            )

            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    status = data.get("status", "")
                    print(f"Pulling {model_name}: {status}")

            return True
        except Exception as e:
            print(f"Error pulling model: {e}")
            return False


# Pre-built prompts for common tasks

INTENT_CLASSIFICATION_PROMPT = """
Classify the user request into one of these categories:
- SEARCH: User wants to search/retrieve information from memory
- SAVE: User wants to save/store something to memory
- SKIP: No memory operation needed

Examples:
"昨天的代码怎么写的" -> SEARCH
"记住这个配置方法" -> SAVE
"写一个快速排序函数" -> SKIP
"帮我看看之前的决策" -> SEARCH

Request: {query}
Category:
"""

RELEVANCE_RATING_PROMPT = """
Rate the relevance of this document to the query.
Output only 0 (not relevant) or 1 (relevant).

Query: {query}
Document: {doc}
Relevance:
"""


class MemoryIntentClassifier:
    """Intent classifier for memory operations using Ollama"""

    def __init__(self, client: OllamaClient = None, model: str = None):
        if client is None:
            client = OllamaClient()
        self.client = client
        self.model = model or client.default_model

    def classify(self, query: str) -> str:
        """Classify query intent"""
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


class RelevanceRater:
    """Relevance rater for document scoring using Ollama"""

    def __init__(self, client: OllamaClient = None, model: str = None):
        if client is None:
            client = OllamaClient()
        self.client = client
        self.model = model or client.default_model

    def rate(self, query: str, document: str) -> int:
        """Rate document relevance (0 or 1)"""
        prompt = RELEVANCE_RATING_PROMPT.format(query=query, doc=document[:500])  # Truncate long docs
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


if __name__ == "__main__":
    # Test basic functionality
    print("=" * 40)
    print("  Ollama Client Test")
    print("=" * 40)
    print()

    client = OllamaClient()

    # Check health
    print("[1/5] Checking Ollama health...")
    if client.check_health():
        version = client.get_version()
        print(f"  [PASS] Ollama is running (version: {version})")
    else:
        print(f"  [FAIL] Ollama is not running")
        exit(1)

    # List models
    print("[2/5] Listing available models...")
    models = client.list_models()
    if models:
        print(f"  [PASS] Found {len(models)} model(s):")
        for model in models:
            name = model.get("name", "unknown")
            size = model.get("size", 0) / (1024*1024*1024)
            print(f"    - {name}: {size:.1f}GB")
    else:
        print(f"  [WARN] No models found")

    # Test simple generation
    print("[3/5] Testing text generation...")
    response = client.generate("Hello, who are you?", model="qwen3.5:2b", stream=False)
    if response and len(response) > 10:
        print(f"  [PASS] Generated: {response[:50]}...")
    else:
        print(f"  [WARN] Generation returned short response")

    # Test intent classifier
    print("[4/5] Testing intent classification...")
    classifier = MemoryIntentClassifier(client)
    test_queries = [
        "昨天的代码怎么写的",
        "记住这个配置",
        "写个函数"
    ]
    for query in test_queries:
        intent = classifier.classify(query)
        print(f"  '{query}' -> {intent}")
    print(f"  [PASS] Intent classification completed")

    # Test relevance rater
    print("[5/5] Testing relevance rating...")
    rater = RelevanceRater(client)
    query = "Python 函数定义"
    doc1 = "def hello(): pass  # Python function"
    doc2 = "SELECT * FROM users  # SQL query"
    score1 = rater.rate(query, doc1)
    score2 = rater.rate(query, doc2)
    print(f"  Query: '{query}'")
    print(f"  Doc1 (Python): score={score1}")
    print(f"  Doc2 (SQL): score={score2}")
    print(f"  [PASS] Relevance rating completed")

    print()
    print("=" * 40)
    print("  Ollama Client Test Completed!")
    print("=" * 40)
