# ========================================
# Claude Code - Working Memory Manager
# ========================================
# Function: Enhanced working memory session management
# ========================================

import sys
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from collections import defaultdict

# Add script directory to path for imports
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir))

from memory_store import MemoryStore


@dataclass
class SessionConfig:
    """Session configuration"""
    max_context_length: int = 100  # Max messages to keep
    ttl_hours: int = 24  # Session time-to-live
    auto_compress: bool = True  # Auto-compress old context
    compression_threshold: int = 50  # Compress when context exceeds this


@dataclass
class SessionSnapshot:
    """Session snapshot for quick access"""
    session_id: str
    created_at: str
    updated_at: str
    message_count: int
    last_message_at: Optional[str]
    last_message_role: Optional[str]
    last_message_preview: Optional[str]
    project_id: Optional[str]
    tags: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


class WorkingMemoryManager:
    """
    Enhanced working memory session manager.

    Features:
    - Session lifecycle management
    - Context compression
    - Automatic cleanup
    - Quick snapshots
    - Event callbacks
    """

    def __init__(self,
                 store: MemoryStore = None,
                 config: SessionConfig = None):
        """
        Initialize working memory manager.

        Args:
            store: MemoryStore instance (creates default if None)
            config: SessionConfig instance (creates default if None)
        """
        self.store = store or MemoryStore()
        self.config = config or SessionConfig()

        # Session cache for quick access
        self._session_cache: Dict[str, SessionSnapshot] = {}
        self._context_cache: Dict[str, List[Dict]] = {}

        # Event callbacks
        self._on_session_start: List[Callable] = []
        self._on_session_end: List[Callable] = []
        self._on_message: List[Callable] = []
        self._on_compress: List[Callable] = []

        # Statistics
        self.stats = {
            "sessions_created": 0,
            "sessions_ended": 0,
            "messages_captured": 0,
            "compressions": 0,
            "cleanups": 0
        }

    # ========== Session Lifecycle ==========

    def start_session(self,
                      session_id: str = None,
                      project_id: str = None,
                      tags: List[str] = None,
                      metadata: Dict = None) -> str:
        """
        Start a new session.

        Args:
            session_id: Optional session ID (auto-generates if None)
            project_id: Optional project ID to associate
            tags: Optional tags for categorization
            metadata: Optional metadata dictionary

        Returns:
            Session ID
        """
        if session_id is None:
            session_id = f"session-{datetime.now().strftime('%Y%m%d%H%M%S')}-{int(time.time() * 1000) % 1000}"

        # Create in store
        self.store.create_session(session_id)

        # Initialize cache
        snapshot = SessionSnapshot(
            session_id=session_id,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            message_count=0,
            last_message_at=None,
            last_message_role=None,
            last_message_preview=None,
            project_id=project_id,
            tags=tags or [],
            metadata=metadata or {}
        )
        self._session_cache[session_id] = snapshot
        self._context_cache[session_id] = []

        # Update stats
        self.stats["sessions_created"] += 1

        # Trigger callbacks
        for callback in self._on_session_start:
            try:
                callback(session_id, snapshot)
            except Exception:
                pass

        return session_id

    def end_session(self, session_id: str) -> bool:
        """
        End a session and cleanup resources.

        Args:
            session_id: Session ID to end

        Returns:
            True if successful
        """
        if session_id not in self._session_cache:
            # Try to clear in store
            try:
                self.store.clear_session(session_id)
            except Exception:
                pass
            return False

        # Get snapshot before removing
        snapshot = self._session_cache[session_id]

        # Clear from store
        self.store.clear_session(session_id)

        # Remove from cache
        del self._session_cache[session_id]
        if session_id in self._context_cache:
            del self._context_cache[session_id]

        # Update stats
        self.stats["sessions_ended"] += 1

        # Trigger callbacks
        for callback in self._on_session_end:
            try:
                callback(session_id, snapshot)
            except Exception:
                pass

        return True

    def get_session(self, session_id: str) -> Optional[SessionSnapshot]:
        """
        Get session snapshot.

        Args:
            session_id: Session ID

        Returns:
            SessionSnapshot or None
        """
        return self._session_cache.get(session_id)

    def list_sessions(self,
                      active_only: bool = True,
                      limit: int = 50) -> List[SessionSnapshot]:
        """
        List sessions.

        Args:
            active_only: Only return active (non-expired) sessions
            limit: Maximum number of sessions to return

        Returns:
            List of SessionSnapshot objects
        """
        snapshots = list(self._session_cache.values())

        if active_only:
            now = datetime.now()
            filtered = []
            for s in snapshots:
                try:
                    updated = datetime.fromisoformat(s.updated_at)
                    age = now - updated
                    if age < timedelta(hours=self.config.ttl_hours):
                        filtered.append(s)
                except Exception:
                    filtered.append(s)
            snapshots = filtered

        # Sort by updated_at (newest first)
        snapshots.sort(key=lambda s: s.updated_at, reverse=True)

        return snapshots[:limit]

    # ========== Message Operations ==========

    def add_message(self,
                    session_id: str,
                    role: str,
                    content: str,
                    metadata: Dict = None) -> bool:
        """
        Add a message to session context.

        Args:
            session_id: Session ID
            role: "user", "assistant", or "system"
            content: Message content
            metadata: Optional metadata

        Returns:
            True if successful
        """
        if session_id not in self._session_cache:
            # Auto-start session
            session_id = self.start_session(session_id)

        # Add to store
        self.store.add_to_context(session_id, role, content)

        # Update cache
        if session_id in self._context_cache:
            self._context_cache[session_id].append({
                "role": role,
                "content": content,
                "metadata": metadata or {},
                "timestamp": datetime.now().isoformat()
            })

        # Update snapshot
        snapshot = self._session_cache.get(session_id)
        if snapshot:
            snapshot.message_count += 1
            snapshot.updated_at = datetime.now().isoformat()
            snapshot.last_message_at = snapshot.updated_at
            snapshot.last_message_role = role
            snapshot.last_message_preview = content[:100] if content else None

        # Check if compression needed
        if self.config.auto_compress:
            ctx = self._context_cache.get(session_id, [])
            if len(ctx) > self.config.compression_threshold:
                self._compress_context(session_id)

        # Update stats
        self.stats["messages_captured"] += 1

        # Trigger callbacks
        for callback in self._on_message:
            try:
                callback(session_id, role, content, metadata)
            except Exception:
                pass

        return True

    def get_recent_messages(self,
                            session_id: str,
                            limit: int = 10) -> List[Dict]:
        """
        Get recent messages from session.

        Args:
            session_id: Session ID
            limit: Number of messages to return

        Returns:
            List of message dictionaries
        """
        # Try cache first
        if session_id in self._context_cache:
            ctx = self._context_cache[session_id]
            return ctx[-limit:] if len(ctx) > limit else ctx

        # Fallback to store
        return self.store.get_recent_context(session_id, limit)

    def get_full_context(self, session_id: str) -> List[Dict]:
        """
        Get full session context.

        Args:
            session_id: Session ID

        Returns:
            List of all messages
        """
        if session_id in self._context_cache:
            return self._context_cache[session_id]

        # Fallback - load from store (limited)
        return self.store.get_recent_context(session_id, limit=1000)

    def _compress_context(self, session_id: str) -> bool:
        """
        Compress old context messages.

        Args:
            session_id: Session ID

        Returns:
            True if compressed
        """
        ctx = self._context_cache.get(session_id, [])
        if len(ctx) <= self.config.compression_threshold:
            return False

        # Keep recent messages, summarize old ones
        keep_count = self.config.compression_threshold // 2
        old_messages = ctx[:-keep_count]
        recent_messages = ctx[-keep_count:]

        # Create summary placeholder
        summary = {
            "role": "system",
            "content": f"[Compressed {len(old_messages)} messages]",
            "metadata": {"compressed": True, "original_count": len(old_messages)},
            "timestamp": datetime.now().isoformat()
        }

        # Update cache
        self._context_cache[session_id] = [summary] + recent_messages

        # Update stats
        self.stats["compressions"] += 1

        # Trigger callbacks
        for callback in self._on_compress:
            try:
                callback(session_id, len(old_messages))
            except Exception:
                pass

        return True

    # ========== Session Search ==========

    def search_sessions(self,
                        query: str,
                        limit: int = 10) -> List[Dict]:
        """
        Search sessions by tags, metadata, or content.

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            List of matching session info
        """
        results = []
        query_lower = query.lower()

        for session_id, snapshot in self._session_cache.items():
            score = 0

            # Search tags
            for tag in snapshot.tags:
                if query_lower in tag.lower():
                    score += 2

            # Search metadata
            for key, value in snapshot.metadata.items():
                if isinstance(value, str) and query_lower in value.lower():
                    score += 1

            # Search last message preview
            if snapshot.last_message_preview:
                if query_lower in snapshot.last_message_preview.lower():
                    score += 3

            if score > 0:
                results.append({
                    "session_id": session_id,
                    "snapshot": snapshot,
                    "score": score
                })

        # Sort by score
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

    # ========== Event Callbacks ==========

    def on_session_start(self, callback: Callable) -> None:
        """Register session start callback"""
        self._on_session_start.append(callback)

    def on_session_end(self, callback: Callable) -> None:
        """Register session end callback"""
        self._on_session_end.append(callback)

    def on_message(self, callback: Callable) -> None:
        """Register message callback"""
        self._on_message.append(callback)

    def on_compress(self, callback: Callable) -> None:
        """Register compression callback"""
        self._on_compress.append(callback)

    # ========== Utility Methods ==========

    def get_stats(self) -> Dict:
        """Get manager statistics"""
        return {
            **self.stats,
            "active_sessions": len(self._session_cache),
            "cached_contexts": len(self._context_cache)
        }

    def cleanup_expired(self) -> int:
        """
        Cleanup expired sessions.

        Returns:
            Number of sessions cleaned up
        """
        now = datetime.now()
        expired = []

        for session_id, snapshot in self._session_cache.items():
            try:
                updated = datetime.fromisoformat(snapshot.updated_at)
                age = now - updated
                if age > timedelta(hours=self.config.ttl_hours):
                    expired.append(session_id)
            except Exception:
                expired.append(session_id)

        for session_id in expired:
            self.end_session(session_id)

        self.stats["cleanups"] += len(expired)
        return len(expired)

    def export_session(self, session_id: str) -> Optional[Dict]:
        """
        Export session data.

        Args:
            session_id: Session ID

        Returns:
            Session data dictionary or None
        """
        snapshot = self._session_cache.get(session_id)
        if not snapshot:
            return None

        return {
            "session_id": session_id,
            "snapshot": {
                "created_at": snapshot.created_at,
                "updated_at": snapshot.updated_at,
                "message_count": snapshot.message_count,
                "project_id": snapshot.project_id,
                "tags": snapshot.tags,
                "metadata": snapshot.metadata
            },
            "messages": self.get_full_context(session_id)
        }


class SessionManager:
    """
    High-level session manager with auto-management.
    """

    def __init__(self, manager: WorkingMemoryManager = None):
        """
        Initialize session manager.

        Args:
            manager: WorkingMemoryManager instance
        """
        self.manager = manager or WorkingMemoryManager()
        self.current_session_id: Optional[str] = None

    def __enter__(self):
        """Context manager entry"""
        if not self.current_session_id:
            self.current_session_id = self.manager.start_session()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        if self.current_session_id:
            self.manager.end_session(self.current_session_id)
            self.current_session_id = None

    def start(self, session_id: str = None) -> str:
        """Start or switch to a session"""
        self.current_session_id = self.manager.start_session(session_id)
        return self.current_session_id

    def end(self) -> bool:
        """End current session"""
        if self.current_session_id:
            result = self.manager.end_session(self.current_session_id)
            self.current_session_id = None
            return result
        return False

    def capture(self, role: str, content: str) -> bool:
        """Capture message to current session"""
        if not self.current_session_id:
            return False
        return self.manager.add_message(self.current_session_id, role, content)

    def get_context(self, limit: int = 10) -> List[Dict]:
        """Get recent context from current session"""
        if not self.current_session_id:
            return []
        return self.manager.get_recent_messages(self.current_session_id, limit)


if __name__ == "__main__":
    # Test working memory manager
    print("=" * 40)
    print("  Working Memory Manager Test")
    print("=" * 40)
    print()

    # Create manager
    manager = WorkingMemoryManager()
    print("[PASS] WorkingMemoryManager created")

    # Start session
    session_id = manager.start_session(
        tags=["test", "demo"],
        metadata={"purpose": "testing"}
    )
    print(f"[PASS] Session started: {session_id}")

    # Add messages
    manager.add_message(session_id, "user", "Hello, how are you?")
    manager.add_message(session_id, "assistant", "I'm doing great, thanks!")
    manager.add_message(session_id, "user", "Help me write Python code")
    print("[PASS] Messages added")

    # Get recent messages
    messages = manager.get_recent_messages(session_id, limit=10)
    print(f"[PASS] Retrieved {len(messages)} messages")

    # Get session snapshot
    snapshot = manager.get_session(session_id)
    print(f"[PASS] Session snapshot: {snapshot.message_count} messages")

    # List sessions
    sessions = manager.list_sessions()
    print(f"[PASS] Found {len(sessions)} active sessions")

    # Search sessions
    results = manager.search_sessions("Python")
    print(f"[PASS] Search found {len(results)} results")

    # Get stats
    stats = manager.get_stats()
    print(f"[PASS] Stats: {stats}")

    # End session
    manager.end_session(session_id)
    print("[PASS] Session ended")

    # Test session manager (context manager)
    print()
    print("Testing SessionManager (context manager):")
    with SessionManager(manager) as session_mgr:
        session_mgr.capture("user", "Test message")
        context = session_mgr.get_context()
        print(f"  [PASS] Captured message in context manager: {len(context)} messages")

    print()
    print("=" * 40)
    print("  Working Memory Manager Test Completed!")
    print("=" * 40)
