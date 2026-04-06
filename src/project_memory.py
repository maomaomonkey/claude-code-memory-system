# ========================================
# Claude Code - Project Memory Manager
# ========================================
# Function: Enhanced project memory persistence and management
# ========================================

import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

# Add script directory to path for imports
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir))

from memory_store import MemoryStore


@dataclass
class ProjectInfo:
    """Project information"""
    project_id: str
    path: str
    name: str
    created_at: str
    updated_at: str
    memory_count: int = 0
    decision_count: int = 0
    tags: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


@dataclass
class MemoryItem:
    """Memory item"""
    id: int
    project_id: str
    type: str
    content: str
    tags: List[str]
    created_at: str
    metadata: Dict = field(default_factory=dict)


@dataclass
class DecisionItem:
    """Decision record"""
    id: int
    project_id: str
    context: str
    decision: str
    rationale: str
    created_at: str
    metadata: Dict = field(default_factory=dict)


class ProjectMemoryManager:
    """
    Enhanced project memory manager.

    Features:
    - Project lifecycle management
    - Typed memory storage
    - Decision tracking
    - Tag-based organization
    - Full-text search
    - Export/import
    """

    def __init__(self, store: MemoryStore = None):
        """
        Initialize project memory manager.

        Args:
            store: MemoryStore instance
        """
        self.store = store or MemoryStore()

        # Cache for quick access
        self._project_cache: Dict[str, ProjectInfo] = {}
        self._memory_cache: Dict[str, List[MemoryItem]] = {}
        self._decision_cache: Dict[str, List[DecisionItem]] = {}

        # Statistics
        self.stats = {
            "projects_created": 0,
            "memories_added": 0,
            "decisions_added": 0
        }

    # ========== Project Operations ==========

    def create_project(self,
                       project_id: str,
                       path: str,
                       name: str = None,
                       tags: List[str] = None,
                       metadata: Dict = None) -> str:
        """
        Create a new project.

        Args:
            project_id: Unique project identifier
            path: Project file system path
            name: Project name (defaults to project_id)
            tags: Optional tags
            metadata: Optional metadata

        Returns:
            Project ID
        """
        # Create in store
        self.store.create_project(project_id, path, name or project_id)

        # Update cache
        project = ProjectInfo(
            project_id=project_id,
            path=path,
            name=name or project_id,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            tags=tags or [],
            metadata=metadata or {}
        )
        self._project_cache[project_id] = project
        self._memory_cache[project_id] = []
        self._decision_cache[project_id] = []

        # Update stats
        self.stats["projects_created"] += 1

        return project_id

    def get_project(self, project_id: str) -> Optional[ProjectInfo]:
        """
        Get project info.

        Args:
            project_id: Project ID

        Returns:
            ProjectInfo or None
        """
        if project_id in self._project_cache:
            return self._project_cache[project_id]

        # Fallback to store
        data = self.store.get_project(project_id)
        if not data:
            return None

        return ProjectInfo(
            project_id=data["id"],
            path=data["path"],
            name=data["name"],
            created_at=data["created_at"],
            updated_at=data["updated_at"]
        )

    def list_projects(self, limit: int = 50) -> List[ProjectInfo]:
        """
        List all projects.

        Args:
            limit: Maximum projects to return

        Returns:
            List of ProjectInfo objects
        """
        # Return cached projects
        projects = list(self._project_cache.values())
        projects.sort(key=lambda p: p.updated_at, reverse=True)
        return projects[:limit]

    def update_project(self,
                       project_id: str,
                       name: str = None,
                       tags: List[str] = None,
                       metadata: Dict = None) -> bool:
        """
        Update project info.

        Args:
            project_id: Project ID
            name: New name
            tags: New tags
            metadata: New metadata

        Returns:
            True if successful
        """
        project = self._project_cache.get(project_id)
        if not project:
            return False

        if name:
            project.name = name
        if tags is not None:
            project.tags = tags
        if metadata is not None:
            project.metadata = metadata

        project.updated_at = datetime.now().isoformat()
        return True

    def delete_project(self, project_id: str) -> bool:
        """
        Delete a project (soft delete - marks as archived).

        Args:
            project_id: Project ID

        Returns:
            True if successful
        """
        if project_id in self._project_cache:
            project = self._project_cache[project_id]
            project.metadata["archived"] = True
            project.updated_at = datetime.now().isoformat()
        return True

    # ========== Memory Operations ==========

    def add_memory(self,
                   project_id: str,
                   mem_type: str,
                   content: str,
                   tags: List[str] = None,
                   metadata: Dict = None) -> int:
        """
        Add memory to project.

        Args:
            project_id: Project ID
            mem_type: Memory type (code, doc, design, etc.)
            content: Memory content
            tags: Optional tags
            metadata: Optional metadata

        Returns:
            Memory ID (simulated)
        """
        # Add to store
        self.store.add_memory(project_id, mem_type, content, tags)

        # Update cache
        memory_id = len(self._memory_cache.get(project_id, [])) + 1
        memory = MemoryItem(
            id=memory_id,
            project_id=project_id,
            type=mem_type,
            content=content,
            tags=tags or [],
            created_at=datetime.now().isoformat(),
            metadata=metadata or {}
        )

        if project_id not in self._memory_cache:
            self._memory_cache[project_id] = []
        self._memory_cache[project_id].append(memory)

        # Update project stats
        project = self._project_cache.get(project_id)
        if project:
            project.memory_count = len(self._memory_cache[project_id])
            project.updated_at = datetime.now().isoformat()

        # Update stats
        self.stats["memories_added"] += 1

        return memory_id

    def get_memories(self,
                     project_id: str,
                     mem_type: str = None,
                     tags: List[str] = None,
                     limit: int = 50) -> List[MemoryItem]:
        """
        Get memories from project.

        Args:
            project_id: Project ID
            mem_type: Optional type filter
            tags: Optional tags filter
            limit: Maximum memories to return

        Returns:
            List of MemoryItem objects
        """
        memories = self._memory_cache.get(project_id, [])

        # Apply filters
        if mem_type:
            memories = [m for m in memories if m.type == mem_type]
        if tags:
            memories = [m for m in memories if any(t in m.tags for t in tags)]

        # Sort by created_at (newest first)
        memories.sort(key=lambda m: m.created_at, reverse=True)
        return memories[:limit]

    def search_memories(self,
                        project_id: str,
                        query: str,
                        limit: int = 20) -> List[MemoryItem]:
        """
        Search memories by content.

        Args:
            project_id: Project ID
            query: Search query
            limit: Maximum results

        Returns:
            List of matching MemoryItem objects
        """
        memories = self._memory_cache.get(project_id, [])
        results = []
        query_lower = query.lower()

        for memory in memories:
            score = 0

            # Search content
            if query_lower in memory.content.lower():
                score += 2

            # Search tags
            for tag in memory.tags:
                if query_lower in tag.lower():
                    score += 1
                    break

            # Search type
            if query_lower in memory.type.lower():
                score += 1

            if score > 0:
                results.append((memory, score))

        # Sort by score
        results.sort(key=lambda x: x[1], reverse=True)
        return [m for m, s in results][:limit]

    def delete_memory(self, project_id: str, memory_id: int) -> bool:
        """
        Delete a memory.

        Args:
            project_id: Project ID
            memory_id: Memory ID

        Returns:
            True if deleted
        """
        memories = self._memory_cache.get(project_id, [])
        for i, memory in enumerate(memories):
            if memory.id == memory_id:
                memories.pop(i)
                return True
        return False

    # ========== Decision Operations ==========

    def add_decision(self,
                     project_id: str,
                     context: str,
                     decision: str,
                     rationale: str,
                     metadata: Dict = None) -> int:
        """
        Add decision record.

        Args:
            project_id: Project ID
            context: Decision context
            decision: The decision made
            rationale: Reasoning

        Returns:
            Decision ID (simulated)
        """
        # Add to store
        self.store.add_decision(project_id, context, decision, rationale)

        # Update cache
        decision_id = len(self._decision_cache.get(project_id, [])) + 1
        decision = DecisionItem(
            id=decision_id,
            project_id=project_id,
            context=context,
            decision=decision,
            rationale=rationale,
            created_at=datetime.now().isoformat(),
            metadata=metadata or {}
        )

        if project_id not in self._decision_cache:
            self._decision_cache[project_id] = []
        self._decision_cache[project_id].append(decision)

        # Update project stats
        project = self._project_cache.get(project_id)
        if project:
            project.decision_count = len(self._decision_cache[project_id])
            project.updated_at = datetime.now().isoformat()

        # Update stats
        self.stats["decisions_added"] += 1

        return decision_id

    def get_decisions(self,
                      project_id: str,
                      limit: int = 20) -> List[DecisionItem]:
        """
        Get decisions from project.

        Args:
            project_id: Project ID
            limit: Maximum decisions to return

        Returns:
            List of DecisionItem objects
        """
        decisions = self._decision_cache.get(project_id, [])
        decisions.sort(key=lambda d: d.created_at, reverse=True)
        return decisions[:limit]

    def search_decisions(self,
                         project_id: str,
                         query: str,
                         limit: int = 10) -> List[DecisionItem]:
        """
        Search decisions.

        Args:
            project_id: Project ID
            query: Search query
            limit: Maximum results

        Returns:
            List of matching DecisionItem objects
        """
        decisions = self._decision_cache.get(project_id, [])
        results = []
        query_lower = query.lower()

        for decision in decisions:
            score = 0

            # Search context
            if query_lower in decision.context.lower():
                score += 1

            # Search decision
            if query_lower in decision.decision.lower():
                score += 2

            # Search rationale
            if query_lower in decision.rationale.lower():
                score += 1

            if score > 0:
                results.append((decision, score))

        # Sort by score
        results.sort(key=lambda x: x[1], reverse=True)
        return [d for d, s in results][:limit]

    # ========== Utility Methods ==========

    def get_project_summary(self, project_id: str) -> Optional[Dict]:
        """
        Get project summary.

        Args:
            project_id: Project ID

        Returns:
            Summary dictionary
        """
        project = self._project_cache.get(project_id)
        if not project:
            return None

        memories = self.get_memories(project_id)
        decisions = self.get_decisions(project_id)

        # Group memories by type
        memories_by_type = {}
        for m in memories:
            if m.type not in memories_by_type:
                memories_by_type[m.type] = 0
            memories_by_type[m.type] += 1

        return {
            "project": {
                "id": project.project_id,
                "name": project.name,
                "path": project.path,
                "created_at": project.created_at,
                "updated_at": project.updated_at,
                "tags": project.tags
            },
            "stats": {
                "memory_count": len(memories),
                "decision_count": len(decisions),
                "memories_by_type": memories_by_type
            },
            "recent_memories": [
                {"type": m.type, "content": m.content[:100], "created_at": m.created_at}
                for m in memories[:5]
            ],
            "recent_decisions": [
                {"decision": d.decision, "created_at": d.created_at}
                for d in decisions[:5]
            ]
        }

    def export_project(self, project_id: str) -> Optional[Dict]:
        """
        Export project data.

        Args:
            project_id: Project ID

        Returns:
            Export dictionary or None
        """
        summary = self.get_project_summary(project_id)
        if not summary:
            return None

        # Add full data
        summary["memories"] = [
            {
                "id": m.id,
                "type": m.type,
                "content": m.content,
                "tags": m.tags,
                "created_at": m.created_at
            }
            for m in self.get_memories(project_id)
        ]
        summary["decisions"] = [
            {
                "id": d.id,
                "context": d.context,
                "decision": d.decision,
                "rationale": d.rationale,
                "created_at": d.created_at
            }
            for d in self.get_decisions(project_id)
        ]

        return summary

    def get_stats(self) -> Dict:
        """Get manager statistics"""
        return {
            **self.stats,
            "cached_projects": len(self._project_cache),
            "cached_memories": sum(len(m) for m in self._memory_cache.values()),
            "cached_decisions": sum(len(d) for d in self._decision_cache.values())
        }


if __name__ == "__main__":
    # Test project memory manager
    print("=" * 40)
    print("  Project Memory Manager Test")
    print("=" * 40)
    print()

    # Create manager
    manager = ProjectMemoryManager()
    print("[PASS] ProjectMemoryManager created")

    # Create project
    project_id = manager.create_project(
        "test-proj-001",
        "/path/to/project",
        "Test Project",
        tags=["test", "demo"],
        metadata={"purpose": "testing"}
    )
    print(f"[PASS] Project created: {project_id}")

    # Add memories
    manager.add_memory(project_id, "code", "def hello(): pass", tags=["python"])
    manager.add_memory(project_id, "design", "MVC architecture", tags=["architecture"])
    manager.add_memory(project_id, "code", "class Service: pass", tags=["python", "class"])
    print("[PASS] Memories added")

    # Add decisions
    manager.add_decision(
        project_id,
        "Need authentication",
        "Use JWT tokens",
        "Simpler than sessions for API"
    )
    manager.add_decision(
        project_id,
        "Database selection",
        "Use PostgreSQL",
        "Better for complex queries"
    )
    print("[PASS] Decisions added")

    # Get memories
    memories = manager.get_memories(project_id)
    print(f"[PASS] Retrieved {len(memories)} memories")

    # Search memories
    results = manager.search_memories(project_id, "python")
    print(f"[PASS] Search found {len(results)} python memories")

    # Get decisions
    decisions = manager.get_decisions(project_id)
    print(f"[PASS] Retrieved {len(decisions)} decisions")

    # Get project summary
    summary = manager.get_project_summary(project_id)
    print(f"[PASS] Project summary: {summary['stats']['memory_count']} memories, {summary['stats']['decision_count']} decisions")

    # List projects
    projects = manager.list_projects()
    print(f"[PASS] Found {len(projects)} projects")

    # Get stats
    stats = manager.get_stats()
    print(f"[PASS] Stats: {stats}")

    print()
    print("=" * 40)
    print("  Project Memory Manager Test Completed!")
    print("=" * 40)
