# ========================================
# Claude Code - Memory Hook
# ========================================
# Function: Automatic memory capture and retrieval trigger
# ========================================

import sys
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

# Add script directory to path for imports
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir))

from memory_store import MemoryStore
from bm25_index import MemoryBM25Index
from hybrid_retriever import HybridRetriever
from intent_classifier import IntentClassifier
from ollama_client import OllamaClient


class MemoryHook:
    """
    Hook for automatic memory capture and retrieval.

    Integrates with Claude Code to:
    1. Auto-save important context to memory
    2. Auto-retrieve relevant memory based on conversation
    3. Log retrieval events for meta-memory optimization
    """

    def __init__(self,
                 store: MemoryStore = None,
                 bm25_index: MemoryBM25Index = None,
                 ollama_client: OllamaClient = None,
                 auto_save: bool = True,
                 auto_retrieve: bool = True,
                 retrieval_threshold: float = 0.6):
        """
        Initialize memory hook.

        Args:
            store: MemoryStore instance (creates default if None)
            bm25_index: MemoryBM25Index instance (creates default if None)
            ollama_client: OllamaClient instance (creates default if None)
            auto_save: Enable automatic memory saving
            auto_retrieve: Enable automatic memory retrieval
            retrieval_threshold: Minimum score for auto-retrieval
        """
        self.store = store or MemoryStore()
        self.bm25_index = bm25_index
        self.ollama_client = ollama_client or OllamaClient()
        self.intent_classifier = IntentClassifier(self.ollama_client)
        self.retriever = None

        if bm25_index:
            self.retriever = HybridRetriever(
                bm25_index=bm25_index,
                ollama_client=self.ollama_client
            )

        self.auto_save = auto_save
        self.auto_retrieve = auto_retrieve
        self.retrieval_threshold = retrieval_threshold

        # Session tracking
        self.current_session_id: Optional[str] = None
        self.current_project_id: Optional[str] = None

        # Statistics
        self.stats = {
            "captures": 0,
            "retrievals": 0,
            "saves": 0
        }

    def start_session(self, session_id: str = None) -> str:
        """
        Start a new session.

        Args:
            session_id: Optional session ID (generates if None)

        Returns:
            Session ID
        """
        if session_id is None:
            session_id = f"session-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        self.store.create_session(session_id)
        self.current_session_id = session_id

        # Log to working memory index
        if self.bm25_index:
            self.bm25_index.add_to_working(
                f"session-{session_id}",
                f"Session started at {datetime.now().isoformat()}",
                {"session_id": session_id, "type": "session_start"}
            )

        return session_id

    def end_session(self) -> bool:
        """
        End current session.

        Returns:
            True if successful
        """
        if self.current_session_id:
            # Clear session context
            self.store.clear_session(self.current_session_id)

            # Log to index
            if self.bm25_index:
                self.bm25_index.add_to_working(
                    f"session-end-{self.current_session_id}",
                    f"Session ended at {datetime.now().isoformat()}",
                    {"session_id": self.current_session_id, "type": "session_end"}
                )
                self.bm25_index.save()

            self.current_session_id = None
            return True
        return False

    def capture_message(self, role: str, content: str) -> bool:
        """
        Capture a conversation message to session context.

        Args:
            role: "user" or "assistant"
            content: Message content

        Returns:
            True if successful
        """
        if not self.current_session_id:
            self.start_session()

        # Add to session context
        self.store.add_to_context(self.current_session_id, role, content)
        self.stats["captures"] += 1

        # Auto-save important content
        if self.auto_save and role == "assistant" and len(content) > 200:
            self._maybe_save_memory(content)

        return True

    def _maybe_save_memory(self, content: str) -> bool:
        """
        Save important content to project memory.

        Args:
            content: Content to potentially save

        Returns:
            True if saved
        """
        # Simple heuristic: save if content contains code or architectural decisions
        code_indicators = ["def ", "class ", "function ", "const ", "let ", "var ",
                          "import ", "from ", "interface ", "type ", "struct "]

        is_important = any(indicator in content for indicator in code_indicators)

        if is_important and self.current_project_id:
            self.store.add_memory(
                self.current_project_id,
                "code",
                content[:2000],  # Truncate long content
                tags=["auto-captured"]
            )
            self.stats["saves"] += 1
            return True

        return False

    def retrieve_context(self, query: str) -> List[Dict]:
        """
        Retrieve relevant context from memory.

        Args:
            query: Search query

        Returns:
            List of relevant documents
        """
        if not self.retriever:
            return []

        start_time = time.time()
        results = self.retriever.retrieve(query)
        duration_ms = (time.time() - start_time) * 1000

        # Log retrieval event
        self.store.log_retrieval(
            query=query,
            intent="SEARCH",
            strategy="hybrid",
            retrieved_count=len(results),
            outcome="success" if results else "empty",
            duration_ms=duration_ms
        )

        self.stats["retrievals"] += 1

        return [
            {
                "content": r.content,
                "score": r.score,
                "source": r.source
            }
            for r in results
        ]

    def auto_retrieve(self, query: str) -> Optional[str]:
        """
        Auto-retrieve context and format for injection.

        Args:
            query: Search query

        Returns:
            Formatted context string or None
        """
        results = self.retrieve_context(query)

        if not results:
            return None

        # Format results for injection
        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(f"[{i}] [{r['source']}] (score: {r['score']:.2f})\n{r['content']}")

        return "\n\n".join(context_parts)

    def set_project(self, project_id: str, path: str = None, name: str = None) -> bool:
        """
        Set current project context.

        Args:
            project_id: Project identifier
            path: Optional project path
            name: Optional project name

        Returns:
            True if successful
        """
        # Create project if not exists
        project = self.store.get_project(project_id)
        if not project:
            self.store.create_project(
                project_id,
                path or f"/project/{project_id}",
                name or project_id
            )

        self.current_project_id = project_id
        return True

    def save_decision(self, context: str, decision: str, rationale: str) -> bool:
        """
        Save an architectural decision to project memory.

        Args:
            context: Decision context
            decision: The decision made
            rationale: Reasoning behind the decision

        Returns:
            True if successful
        """
        if not self.current_project_id:
            return False

        self.store.add_decision(
            self.current_project_id,
            context,
            decision,
            rationale
        )
        return True

    def get_session_summary(self) -> Dict:
        """
        Get current session summary.

        Returns:
            Session summary dictionary
        """
        if not self.current_session_id:
            return {}

        session = self.store.get_session(self.current_session_id)
        if not session:
            return {}

        recent_context = self.store.get_recent_context(self.current_session_id, limit=10)

        return {
            "session_id": self.current_session_id,
            "created_at": session.get("created_at"),
            "updated_at": session.get("updated_at"),
            "recent_messages": len(recent_context),
            "project_id": self.current_project_id
        }

    def get_stats(self) -> Dict:
        """
        Get memory hook statistics.

        Returns:
            Statistics dictionary
        """
        return {
            **self.stats,
            "current_session": self.current_session_id,
            "current_project": self.current_project_id,
            "memory_stats": self.store.get_stats()
        }


class HookManager:
    """
    Manager for memory hooks and event handling.
    """

    def __init__(self):
        """Initialize hook manager"""
        self.hooks: Dict[str, MemoryHook] = {}
        self.global_hook = MemoryHook()

    def get_hook(self, session_id: str = None) -> MemoryHook:
        """
        Get or create hook for session.

        Args:
            session_id: Optional session ID

        Returns:
            MemoryHook instance
        """
        if session_id and session_id in self.hooks:
            return self.hooks[session_id]
        return self.global_hook

    def create_hook(self, session_id: str) -> MemoryHook:
        """
        Create a new session-specific hook.

        Args:
            session_id: Session identifier

        Returns:
            MemoryHook instance
        """
        hook = MemoryHook()
        hook.start_session(session_id)
        self.hooks[session_id] = hook
        return hook

    def remove_hook(self, session_id: str) -> bool:
        """
        Remove session hook.

        Args:
            session_id: Session identifier

        Returns:
            True if removed
        """
        if session_id in self.hooks:
            self.hooks[session_id].end_session()
            del self.hooks[session_id]
            return True
        return False

    def broadcast(self, event: str, data: Dict) -> Dict[str, Any]:
        """
        Broadcast event to all hooks.

        Args:
            event: Event name
            data: Event data

        Returns:
            Results from each hook
        """
        results = {}
        for session_id, hook in self.hooks.items():
            if hasattr(hook, event):
                method = getattr(hook, event)
                if callable(method):
                    results[session_id] = method(**data)
        return results


# Global hook manager instance
hook_manager = HookManager()


def on_message(role: str, content: str, session_id: str = None) -> None:
    """
    Handle incoming message event.

    Args:
        role: "user" or "assistant"
        content: Message content
        session_id: Optional session ID
    """
    hook = hook_manager.get_hook(session_id)
    hook.capture_message(role, content)


def on_tool_call(tool_name: str, params: Dict, session_id: str = None) -> None:
    """
    Handle tool call event.

    Args:
        tool_name: Name of tool being called
        params: Tool parameters
        session_id: Optional session ID
    """
    # Log tool usage to memory
    hook = hook_manager.get_hook(session_id)
    hook.capture_message(
        "system",
        f"Tool call: {tool_name}({json.dumps(params, ensure_ascii=False)})"
    )


def on_retrieval_request(query: str, session_id: str = None) -> Optional[str]:
    """
    Handle retrieval request.

    Args:
        query: Search query
        session_id: Optional session ID

    Returns:
        Retrieved context or None
    """
    hook = hook_manager.get_hook(session_id)
    return hook.auto_retrieve(query)


if __name__ == "__main__":
    # Test memory hook
    print("=" * 40)
    print("  Memory Hook Test")
    print("=" * 40)
    print()

    # Create hook
    hook = MemoryHook(auto_save=True, auto_retrieve=True)
    print("[PASS] MemoryHook created")

    # Start session
    session_id = hook.start_session()
    print(f"[PASS] Session started: {session_id}")

    # Set project
    hook.set_project("test-project", "/test/path", "Test Project")
    print("[PASS] Project set")

    # Capture messages
    hook.capture_message("user", "帮我写个快速排序")
    hook.capture_message(
        "assistant",
        """
def quicksort(arr):
    if len(arr) <= 1:
        return arr
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return quicksort(left) + middle + quicksort(right)
"""
    )
    print("[PASS] Messages captured")

    # Save decision
    hook.save_decision(
        context="Need sorting algorithm",
        decision="Use quicksort",
        rationale="Simple and efficient for average cases"
    )
    print("[PASS] Decision saved")

    # Get summary
    summary = hook.get_session_summary()
    print(f"[PASS] Session summary: {summary}")

    # Get stats
    stats = hook.get_stats()
    print(f"[PASS] Stats: {stats}")

    # End session
    hook.end_session()
    print("[PASS] Session ended")

    print()
    print("=" * 40)
    print("  Memory Hook Test Completed!")
    print("=" * 40)
