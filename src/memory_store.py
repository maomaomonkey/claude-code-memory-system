# ========================================
# Claude Code - Memory Store
# ========================================
# Function: Nested memory storage core
# ========================================

import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

class MemoryStore:
    """Nested memory storage for Claude Code"""

    def __init__(self, base_path: str = None):
        if base_path is None:
            base_path = Path.home() / ".claude" / "memory"
        self.base_path = Path(base_path)

        # Initialize databases
        self.working_db = self.base_path / "working" / "working.db"
        self.project_db = self.base_path / "projects" / "projects.db"
        self.meta_db = self.base_path / "meta" / "meta.db"

        # Create directories
        self._ensure_dirs()

        # Initialize databases
        self._init_working_db()
        self._init_project_db()
        self._init_meta_db()

    def _ensure_dirs(self):
        """Ensure all directories exist"""
        dirs = ["working", "projects", "domains", "embeddings", "indexes", "logs", "meta"]
        for d in dirs:
            (self.base_path / d).mkdir(parents=True, exist_ok=True)

    def _init_working_db(self):
        """Initialize working memory database"""
        conn = sqlite3.connect(self.working_db)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                created_at TEXT,
                updated_at TEXT,
                context TEXT,
                variables TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS context (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                role TEXT,
                content TEXT,
                timestamp TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        """)

        conn.commit()
        conn.close()

    def _init_project_db(self):
        """Initialize project memory database"""
        conn = sqlite3.connect(self.project_db)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                path TEXT,
                name TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT,
                type TEXT,
                content TEXT,
                tags TEXT,
                created_at TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT,
                context TEXT,
                decision TEXT,
                rationale TEXT,
                created_at TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
        """)

        conn.commit()
        conn.close()

    def _init_meta_db(self):
        """Initialize meta memory database"""
        conn = sqlite3.connect(self.meta_db)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS retrieval_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                query TEXT,
                intent TEXT,
                strategy TEXT,
                retrieved_count INTEGER,
                outcome TEXT,
                duration_ms REAL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS strategies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                success_count INTEGER DEFAULT 0,
                fail_count INTEGER DEFAULT 0,
                last_used TEXT
            )
        """)

        conn.commit()
        conn.close()

    # Working Memory Operations

    def create_session(self, session_id: str) -> bool:
        """Create a new session"""
        conn = sqlite3.connect(self.working_db)
        cursor = conn.cursor()

        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO sessions (id, created_at, updated_at, context, variables)
            VALUES (?, ?, ?, ?, ?)
        """, (session_id, now, now, json.dumps([]), json.dumps({})))

        conn.commit()
        conn.close()
        return True

    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session data"""
        conn = sqlite3.connect(self.working_db)
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
        row = cursor.fetchone()

        conn.close()

        if row:
            return {
                "id": row[0],
                "created_at": row[1],
                "updated_at": row[2],
                "context": json.loads(row[3]),
                "variables": json.loads(row[4])
            }
        return None

    def add_to_context(self, session_id: str, role: str, content: str) -> bool:
        """Add to session context"""
        conn = sqlite3.connect(self.working_db)
        cursor = conn.cursor()

        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO context (session_id, role, content, timestamp)
            VALUES (?, ?, ?, ?)
        """, (session_id, role, content, now))

        cursor.execute("""
            UPDATE sessions SET updated_at = ? WHERE id = ?
        """, (now, session_id))

        conn.commit()
        conn.close()
        return True

    def get_recent_context(self, session_id: str, limit: int = 10) -> List[Dict]:
        """Get recent context from session"""
        conn = sqlite3.connect(self.working_db)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT role, content, timestamp FROM context
            WHERE session_id = ?
            ORDER BY id DESC LIMIT ?
        """, (session_id, limit))

        rows = cursor.fetchall()
        conn.close()

        return [
            {"role": row[0], "content": row[1], "timestamp": row[2]}
            for row in reversed(rows)
        ]

    def clear_session(self, session_id: str) -> bool:
        """Clear session context"""
        conn = sqlite3.connect(self.working_db)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM context WHERE session_id = ?", (session_id,))
        cursor.execute("""
            UPDATE sessions SET updated_at = ?, context = ? WHERE id = ?
        """, (datetime.now().isoformat(), json.dumps([]), session_id))

        conn.commit()
        conn.close()
        return True

    # Project Memory Operations

    def create_project(self, project_id: str, path: str, name: str) -> bool:
        """Create a new project"""
        conn = sqlite3.connect(self.project_db)
        cursor = conn.cursor()

        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO projects (id, path, name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
        """, (project_id, path, name, now, now))

        conn.commit()
        conn.close()
        return True

    def get_project(self, project_id: str) -> Optional[Dict]:
        """Get project data"""
        conn = sqlite3.connect(self.project_db)
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                "id": row[0],
                "path": row[1],
                "name": row[2],
                "created_at": row[3],
                "updated_at": row[4]
            }
        return None

    def add_memory(self, project_id: str, mem_type: str, content: str, tags: List[str] = None) -> bool:
        """Add a memory to project"""
        conn = sqlite3.connect(self.project_db)
        cursor = conn.cursor()

        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO memories (project_id, type, content, tags, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (project_id, mem_type, content, json.dumps(tags or []), now))

        conn.commit()
        conn.close()
        return True

    def add_decision(self, project_id: str, context: str, decision: str, rationale: str) -> bool:
        """Add a decision record"""
        conn = sqlite3.connect(self.project_db)
        cursor = conn.cursor()

        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO decisions (project_id, context, decision, rationale, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (project_id, context, decision, rationale, now))

        conn.commit()
        conn.close()
        return True

    def get_memories(self, project_id: str, mem_type: str = None) -> List[Dict]:
        """Get memories from project"""
        conn = sqlite3.connect(self.project_db)
        cursor = conn.cursor()

        if mem_type:
            cursor.execute("""
                SELECT type, content, tags, created_at FROM memories
                WHERE project_id = ? AND type = ?
                ORDER BY id DESC
            """, (project_id, mem_type))
        else:
            cursor.execute("""
                SELECT type, content, tags, created_at FROM memories
                WHERE project_id = ?
                ORDER BY id DESC
            """, (project_id,))

        rows = cursor.fetchall()
        conn.close()

        return [
            {"type": row[0], "content": row[1], "tags": json.loads(row[2]), "created_at": row[3]}
            for row in rows
        ]

    # Meta Memory Operations

    def log_retrieval(self, query: str, intent: str, strategy: str,
                      retrieved_count: int, outcome: str, duration_ms: float) -> int:
        """Log a retrieval event"""
        conn = sqlite3.connect(self.meta_db)
        cursor = conn.cursor()

        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO retrieval_logs
            (timestamp, query, intent, strategy, retrieved_count, outcome, duration_ms)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (now, query, intent, strategy, retrieved_count, outcome, duration_ms))

        log_id = cursor.lastrowid

        # Update strategy stats
        cursor.execute("SELECT id FROM strategies WHERE name = ?", (strategy,))
        row = cursor.fetchone()

        if row:
            if outcome == "success":
                cursor.execute("""
                    UPDATE strategies SET success_count = success_count + 1, last_used = ?
                    WHERE id = ?
                """, (now, row[0]))
            else:
                cursor.execute("""
                    UPDATE strategies SET fail_count = fail_count + 1, last_used = ?
                    WHERE id = ?
                """, (now, row[0]))
        else:
            success = 1 if outcome == "success" else 0
            fail = 0 if outcome == "success" else 1
            cursor.execute("""
                INSERT INTO strategies (name, success_count, fail_count, last_used)
                VALUES (?, ?, ?, ?)
            """, (strategy, success, fail, now))

        conn.commit()
        conn.close()
        return log_id

    def get_strategy_stats(self) -> List[Dict]:
        """Get strategy statistics"""
        conn = sqlite3.connect(self.meta_db)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT name, success_count, fail_count, last_used FROM strategies
            ORDER BY success_count DESC
        """)

        rows = cursor.fetchall()
        conn.close()

        return [
            {
                "name": row[0],
                "success_count": row[1],
                "fail_count": row[2],
                "success_rate": row[1] / (row[1] + row[2]) if (row[1] + row[2]) > 0 else 0,
                "last_used": row[3]
            }
            for row in rows
        ]

    def get_recent_logs(self, limit: int = 50) -> List[Dict]:
        """Get recent retrieval logs"""
        conn = sqlite3.connect(self.meta_db)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT timestamp, query, intent, strategy, retrieved_count, outcome, duration_ms
            FROM retrieval_logs
            ORDER BY id DESC LIMIT ?
        """, (limit,))

        rows = cursor.fetchall()
        conn.close()

        return [
            {
                "timestamp": row[0],
                "query": row[1],
                "intent": row[2],
                "strategy": row[3],
                "retrieved_count": row[4],
                "outcome": row[5],
                "duration_ms": row[6]
            }
            for row in rows
        ]

    # Utility methods

    def get_stats(self) -> Dict:
        """Get memory system statistics"""
        stats = {}

        # Working memory stats
        conn = sqlite3.connect(self.working_db)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM sessions")
        stats["sessions"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM context")
        stats["context_entries"] = cursor.fetchone()[0]
        conn.close()

        # Project memory stats
        conn = sqlite3.connect(self.project_db)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM projects")
        stats["projects"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM memories")
        stats["memories"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM decisions")
        stats["decisions"] = cursor.fetchone()[0]
        conn.close()

        # Meta memory stats
        conn = sqlite3.connect(self.meta_db)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM retrieval_logs")
        stats["retrieval_logs"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM strategies")
        stats["strategies"] = cursor.fetchone()[0]
        conn.close()

        return stats


if __name__ == "__main__":
    # Test basic functionality
    import time
    ts = int(time.time())
    store = MemoryStore()

    # Test session with unique ID
    session_id = f"test-{ts}"
    store.create_session(session_id)
    store.add_to_context(session_id, "user", "Hello")
    store.add_to_context(session_id, "assistant", "Hi there!")

    context = store.get_recent_context(session_id)
    print(f"Context: {context}")

    # Test project with unique ID
    project_id = f"proj-{ts}"
    store.create_project(project_id, "/path/to/project", "Test Project")
    store.add_memory(project_id, "code", "def hello(): pass", ["python", "utility"])
    store.add_decision(project_id, "need auth", "use JWT", "simpler than sessions")

    memories = store.get_memories(project_id)
    print(f"Memories: {memories}")

    # Test meta
    store.log_retrieval(f"test query {ts}", "SEARCH", "BM25+0.8B", 5, "success", 150.5)
    stats = store.get_strategy_stats()
    print(f"Strategy stats: {stats}")

    # Overall stats
    overall = store.get_stats()
    print(f"Overall stats: {overall}")

    print("\nMemoryStore test completed successfully!")
